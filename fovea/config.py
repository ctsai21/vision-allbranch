SPLUNK_HOST = 'splunk.jpl.nasa.gov'
SPLUNK_PORT = 8089
SPLUNK_USER = 'dsn_dcd-application'
SPLUNK_CREDENTIALS_FILE = 'splunk_credentials.txt'
SPLUNK_APP = 'jpl_dsn_dcd'
SPLUNK_INTERVAL = 60 # interval in seconds between queries to check for new splunk data
SPLUNK_MIGRATE_WINDOW = 1 # number of days worth of historical data to migrate

DB_HOST = 'localhost'
DB_PORT = 3306
DB_PATH = '/var/lib/db'
DB_CREDENTIALS_FILE = 'db_credentials.txt'
DB_BACKFILL_WINDOW = 1 # number of hours worth of data from the current time to backfill DB

STATIONS_JSON_PATH = 'stations.json'
SPACECRAFT_JSON_PATH = 'spacecraft.json'
CHANNELS_JSON_PATH = 'channels.json'

EMAIL_NOTIF = 0
EMAIL_NOTIF_FILE = 'emailnotif.txt'