import os
from typing import Dict
from busybus.models.scenario import Scenario
from busybus.models.loader import ScenarioLoader

def load_bootstrap_scenarios() -> Dict[str, Scenario]:
    """
    Loads all 5 real JSON scenario configurations from the disk using ScenarioLoader.
    Decouples UI and model validation checks from hardcoded values.
    """
    scenarios = {}
    
    # Locate scenarios directory relative to this file
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    scenarios_dir = os.path.join(project_root, "scenarios")
    
    for i in range(1, 6):
        file_name = f"scenario{i}.json"
        file_path = os.path.join(scenarios_dir, file_name)
        
        # Safe fallback: if file path resolved does not exist, let's look in subfolder or raise
        if not os.path.exists(file_path):
            # Fallback path if run from workspace root
            file_path = os.path.join("busybus", "scenarios", file_name)
            
        try:
            scenario = ScenarioLoader.load_from_json(file_path)
            scenarios[f"scenario_{i}"] = scenario
        except Exception as e:
            # Raise detailed loading exception to capture error early
            raise RuntimeError(f"Critical Error: Failed loading required scenario file '{file_name}': {e}")
            
    return scenarios
