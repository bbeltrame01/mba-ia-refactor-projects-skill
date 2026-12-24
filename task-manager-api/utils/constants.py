VALID_STATUSES = ['pending', 'in_progress', 'done', 'cancelled']
CLOSED_STATUSES = ('done', 'cancelled')
VALID_ROLES = ['user', 'admin', 'manager']

MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_MAX = 2

MIN_TITLE_LENGTH = 3
MAX_TITLE_LENGTH = 200
MIN_PASSWORD_LENGTH = 4
DEFAULT_COLOR = '#000000'
EMAIL_PATTERN = r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$'
DATE_FORMAT = '%Y-%m-%d'
RECENT_DAYS = 7
