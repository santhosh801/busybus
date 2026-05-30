import json
import logging
from busybus.models.scenario import Scenario
from busybus.models.validation import ScenarioValidator

logger = logging.getLogger("busybus.loader")

class ScenarioLoader:
    """
    Utility class to load and validate scenarios from external data files.
    Decouples scenario data storage from application logic.
    """
    @staticmethod
    def load_from_json(file_path: str) -> Scenario:
        """
        Loads a Scenario object from a JSON file.
        Runs validation checks automatically and raises ValueError if invalid.
        """
        logger.info(f"Loading scenario configuration from file: {file_path}")
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"Scenario configuration file not found at: {file_path}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Scenario file '{file_path}' contains invalid JSON formatting: {e}")

        # Standard Pydantic validation of data types
        try:
            scenario = Scenario.model_validate(raw_data)
        except Exception as e:
            raise ValueError(f"Scenario file '{file_path}' failed schema validation checks: {e}")

        # Business rules validation (e.g. unique buses, segment existence)
        is_valid, validation_errors = ScenarioValidator.validate_scenario(scenario)
        if not is_valid:
            error_msg = "\n".join(validation_errors)
            raise ValueError(
                f"Scenario file '{file_path}' loaded successfully but failed logical integrity checks:\n{error_msg}"
            )
            
        logger.info(f"Scenario '{scenario.name}' loaded and verified successfully.")
        return scenario
