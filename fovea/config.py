AWS_DB_HOST = 'dcd-vision-acct-db.cluster-ro-cud5gemoxpx3.us-gov-west-1.rds.amazonaws.com'
AWS_DB_PORT = 3306
AWS_DB_CREDENTIALS_FILE = 'aws_db_credentials.txt'
AWS_DB_INTERVAL = 60 # interval in seconds between queries to check for new AWS DB data
AWS_DB_MIGRATE_WINDOW = 1 # number of days worth of historical data to migrate
AWS_DB_MIGRATE_START = "2024-01-20" # Date to start backfill. Format = YYYY-MM-DD
AWS_DB_NAME = 'dcdAcct'

DB_HOST = 'localhost'
DB_PORT = 3306
DB_PATH = '/var/lib/db'
DB_CREDENTIALS_FILE = 'db_credentials.txt'
DB_BACKFILL_WINDOW = 0.01 # number of hours worth of data from the current time to backfill DB

REALTIME_WINDOW = 45 # Window (in minutes) for realtime streams

STATIONS_JSON_PATH = 'stations.json'
SPACECRAFT_JSON_PATH = 'spacecraft.json'
CHANNELS_JSON_PATH = 'channels.json'

EMAIL_NOTIF = 0
EMAIL_NOTIF_FILE = 'emailnotif.txt'

LOGGING_JSON_PATH = 'logging.json'
ENABLE_LOGGING = 0 # Set to 1 to enable fovea logging