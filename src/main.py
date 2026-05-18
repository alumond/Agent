import logging

from config import Config
from agents.analyst import Analyst
from agents.decision_maker import DecisionMaker
from agents.watcher import Watcher
from storage import Storage


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = Config.load()
    storage = Storage(config.history_db_path)

    watcher = Watcher(config, storage)
    analyst = Analyst(config)
    decision_maker = DecisionMaker(config)

    observations = watcher.run()
    if not observations:
        logging.info("No observations found in the configured Google Sheet.")
        return

    for observation in observations:
        storage.save_observation(observation)

        if observation.status != "off_track":
            logging.info(f"Indicator on track: {observation.indicator}")
            continue

        history = storage.load_recent_observations(observation.indicator, limit=4)
        assessment = analyst.assess(observation, history)
        storage.save_assessment(assessment)

        decision = decision_maker.decide(observation, assessment)
        storage.save_decision(decision)

        logging.info(
            "Processed indicator %s: decision=%s, status=%s",
            observation.indicator,
            decision.decision_level,
            decision.execution_status,
        )


if __name__ == "__main__":
    main()
