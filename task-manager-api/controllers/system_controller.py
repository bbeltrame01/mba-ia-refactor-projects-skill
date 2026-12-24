from utils.time_utils import utc_now


def health():
    return {'status': 'ok', 'timestamp': str(utc_now())}


def index():
    return {'message': 'Task Manager API', 'version': '1.0'}
