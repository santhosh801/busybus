from typing import Tuple, List, Set
from busybus.models.scenario import Scenario

class ScenarioValidator:
    """
    Validates scenario configurations prior to scheduler execution.
    Catches data entry errors, duplicate bus IDs, missing segments, invalid references, and weights anomalies.
    """
    @staticmethod
    def validate_scenario(scenario: Scenario) -> Tuple[bool, List[str]]:
        """
        Runs the complete suite of validations.
        Returns:
            Tuple[bool, List[str]]: (is_valid, list_of_error_messages)
        """
        errors = []
        
        # Run checks sequentially
        ScenarioValidator._check_duplicate_buses(scenario, errors)
        ScenarioValidator._check_invalid_stations(scenario, errors)
        ScenarioValidator._check_invalid_operators(scenario, errors)
        ScenarioValidator._check_missing_route_segments(scenario, errors)
        ScenarioValidator._check_weight_config(scenario, errors)
        
        return len(errors) == 0, errors

    @staticmethod
    def _check_duplicate_buses(scenario: Scenario, errors: List[str]):
        """
        Checks that every bus in the scenario fleet has a globally unique ID.
        """
        seen_bus_ids = set()
        for bus in scenario.buses:
            if bus.bus_id in seen_bus_ids:
                errors.append(f"Validation Error: Duplicate Bus ID found: '{bus.bus_id}'. Every bus must be unique.")
            seen_bus_ids.add(bus.bus_id)

    @staticmethod
    def _check_invalid_stations(scenario: Scenario, errors: List[str]):
        """
        Validates that every stop in the route exists in the stations list.
        """
        station_ids = {s.station_id for s in scenario.stations}
        
        # Check scenario route stops
        for stop in scenario.route.stops:
            if stop not in station_ids:
                errors.append(f"Validation Error: Route stop '{stop}' is not defined in the stations list.")

    @staticmethod
    def _check_invalid_operators(scenario: Scenario, errors: List[str]):
        """
        Checks that all buses reference valid operator IDs defined in the scenario.
        """
        operator_ids = {op.operator_id for op in scenario.operators}
        for bus in scenario.buses:
            if bus.operator_id not in operator_ids:
                errors.append(
                    f"Validation Error: Bus '{bus.bus_id}' lists operator '{bus.operator_id}', "
                    "which is not defined in the operators registry."
                )

    @staticmethod
    def _check_missing_route_segments(scenario: Scenario, errors: List[str]):
        """
        Ensures every adjacent stops pair in route stops has a corresponding segment.
        """
        stops = scenario.route.stops
        for i in range(len(stops) - 1):
            origin = stops[i]
            destination = stops[i + 1]
            try:
                scenario.route.get_segment(origin, destination)
            except ValueError:
                errors.append(
                    f"Validation Error: Missing route segment connecting '{origin}' "
                    f"and '{destination}'. Distance metric cannot be resolved."
                )

    @staticmethod
    def _check_weight_config(scenario: Scenario, errors: List[str]):
        """
        Validates that soft rule penalty weight coefficients are present and non-negative.
        """
        weights = scenario.weights
        if weights.individual < 0.0:
            errors.append(f"Validation Error: 'individual' delay weight is negative ({weights.individual}). Must be >= 0.")
        if weights.operator < 0.0:
            errors.append(f"Validation Error: 'operator' priority weight is negative ({weights.operator}). Must be >= 0.")
        if weights.overall < 0.0:
            errors.append(f"Validation Error: 'overall' grid optimization weight is negative ({weights.overall}). Must be >= 0.")
