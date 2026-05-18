import argparse
import hashlib
import json
import logging
import time
from typing import Optional

from agents.analyst import Analyst
from agents.decision_maker import DecisionMaker
from agents.watcher import Watcher
from config import Config
from models import Observation
from storage import Storage


def observation_fingerprint(observation: Observation) -> str:
    payload = {
        "row_key": observation.row_key,
        "indicator": observation.indicator,
        "actual": observation.actual,
        "target": observation.target,
        "variance": observation.variance,
        "percent_gap": observation.percent_gap,
        "status": observation.status,
        "row_date": observation.row_date,
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def should_alert(storage: Storage, observation: Observation, fingerprint: str) -> bool:
    if observation.status != "off_track" or not observation.row_key:
        return False

    state = storage.get_row_update_state(observation.row_key)
    if state is None:
        return True

    row_changed = state["last_fingerprint"] != fingerprint
    already_alerted = state["last_alerted_fingerprint"] == fingerprint
    return row_changed and not already_alerted


def process_once(config: Config, storage: Storage, baseline_only: bool = False) -> int:
    watcher = Watcher(config, storage)
    analyst = Analyst(config)
    decision_maker = DecisionMaker(config)
    processed = 0

    for observation in watcher.run():
        if not observation.row_key:
            continue

        fingerprint = observation_fingerprint(observation)
        alert = should_alert(storage, observation, fingerprint)
        storage.save_row_update_state(observation.row_key, fingerprint)

        if baseline_only or not alert:
            continue

        storage.save_observation(observation)
        history = storage.load_recent_observations(observation.indicator, limit=4)
        assessment = analyst.assess(observation, history)
        storage.save_assessment(assessment)

        decision = decision_maker.decide(observation, assessment)
        storage.save_decision(decision)
        storage.mark_row_alerted(observation.row_key, fingerprint)
        processed += 1

        logging.info(
            "Triggered row %s (%s): decision=%s, status=%s",
            observation.source_row_number,
            observation.indicator,
            decision.decision_level,
            decision.execution_status,
        )

    return processed


def main(argv: Optional[list[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Poll the configured Google Sheet and alert on qualifying row updates.")
    parser.add_argument("--interval", type=int, default=60, help="Seconds between polling checks.")
    parser.add_argument("--once", action="store_true", help="Check once and exit.")
    parser.add_argument(
        "--baseline",
        action="store_true",
        help="Record current rows as already seen without sending alerts.",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = Config.load()
    storage = Storage(config.history_db_path)

    while True:
        processed = process_once(config, storage, baseline_only=args.baseline)
        logging.info("Trigger check complete: %s alert(s) sent.", processed)

        if args.once or args.baseline:
            return

        time.sleep(args.interval)


if __name__ == "__main__":
    main()
