"""Fixed facts about the farm, shared by the data layer and the UI."""

RATED_MW = 2.05  # per turbine (turbine.rated_power_kw = 2050)
TURBINES = list(range(1, 7))
INTERVALS_PER_HOUR = 6  # 10-minute data

# Turbine states (display labels of turbine_state_10min.state), in display order.
STATES = ['Generating', 'Idle', 'Curtailed', 'Fault', 'No data']
NORMAL_STATES = ['Generating', 'Idle']

SEASONS = {'DJF': [12, 1, 2], 'MAM': [3, 4, 5], 'JJA': [6, 7, 8], 'SON': [9, 10, 11]}
