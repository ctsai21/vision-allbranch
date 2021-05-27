import os
import sys
import time
import tarfile
import mariadb
import splunklib.client as client
import splunklib.results as results
from splunklib.binding import AuthenticationError
from getpass import getpass

import config
import schema

def get_db_credentials():
    """
    Get MariaDB credentials.

    Future implementation may use something like keyring to securely store
    the credentials.
    """
    cred = {}
    try:
        with open(config.DB_CREDENTIALS_FILE, 'r') as f:
            cred['user'], cred['pass'] = f.read().splitlines()
            print(f'DB user is "{cred["user"]}".')
    except IOError:
        print(f"DB credentials not found. Provide {config.DB_CREDENTIALS_FILE}.")
        sys.exit(1)
    return cred

def get_splunk_credentials():
    """
    Get Splunk application credentials.

    Future implementation may use something like keyring to securely store
    the credentials. For now, the user has to enter the password.
    """
    cred = {}
    try:
        with open(config.SPLUNK_CREDENTIALS_FILE, 'r') as f:
            cred['user'], cred['pass'] = f.read().splitlines()
            print(f'Splunk user is "{cred["user"]}".')
    except IOError:
        print("Splunk credentials not found.")
        cred['user'] = config.SPLUNK_USER
        cred['pass'] = getpass(f"Enter password for Splunk user '{config.SPLUNK_USER}':\t")
    return cred

def dump_tar(db_name, dump_cmd, db_user, db_pass):
    export_sql = db_name + '.sql'
    export_file = db_name + '_' + 'db' + '_' + time.strftime('%Y-%m-%dT%H%M%S') + '.tgz'

    if os.path.isfile(export_sql):
        os.remove(export_sql)
    os.system(dump_cmd + " -u %s -p%s --databases %s > %s" % (db_user, db_pass, db_name, export_sql))
    tar = tarfile.open(export_file, 'w:gz')
    tar.add(export_sql)
    tar.close()
    os.remove(export_sql)

def drop_db(db_name, db_conn):
    cursor = db_conn.cursor()
    cursor.execute("DROP DATABASE IF EXISTS %s" % db_name)


def initialize_db(db_name, db_conn):
    """
    Set up MariaDB DB and tables if not done already

    st_sc_data_table columns:
    ['msgSrc', 'scId']

    tlm_stream_data_table columns:
    ['scId', 'msgSrc', 'dssId', 'equipId', 'vsId', 'vcId', 'pcId', 'dlBand', 'dataType', 'dataRoute',
    'dataStartTime', 'msgTime', 'msgType', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']

    trk_stream_data_table columns:
    ['scId', 'msgSrc', 'dssId', 'trkType', 'trkSubType', 'trkChanNum', 'dataRoute', 'dataStartTime',
    'msgTime', 'msgType', 'minLatency', 'avgLatency', 'maxLatency', 'bitRate', 'recordCount']
    """
    cursor = db_conn.cursor()
    cursor.execute("CREATE DATABASE IF NOT EXISTS %s" % db_name)
    cursor.execute("USE %s" % db_name)
    cursor.execute(schema.DB_ST_SC_TABLE)
    cursor.execute(schema.DB_TLM_STREAM_TABLE)
    cursor.execute(schema.DB_TRK_STREAM_TABLE)

def do_export_search(search_query, service, time_window):
    kwargs_export = {
        'earliest_time': time_window,
        'latest_time': 'now',
        'search_mode': 'normal'
    }
    search_results = service.jobs.export(search_query, **kwargs_export)
    return search_results

def update_sc_list(db_name, db_conn, service):
    print("Updating st_sc_list_table (stations and their connected spacecraft)")
    search_query = schema.SPLUNK_SC_QUERY
    cursor = db_conn.cursor()
    cursor.execute("USE %s" % db_name)
    row_num = 0
    for result in results.ResultsReader(do_export_search(search_query, service, '-45m')):
        if isinstance(result, dict) and len(result) == 2:
            if type(result['scId']) == list:
                scId = ','.join(result['scId'])
            else:
                scId = result['scId']
            cursor.execute(
                "INSERT INTO st_sc_list_table VALUES (%s,%s) ON DUPLICATE KEY UPDATE scId=%s",
                (result['msgSrc'], scId, scId)
            )
            row_num += 1
            sys.stdout.write("\rProcessed %s rows" % row_num)
            sys.stdout.flush()
    db_conn.commit()
    print("\r")

def update_tlm_stream_data(db_name, db_conn, service):
    print("Updating tlm_stream_data_table (accountability data for telemetry streams)")
    search_query = schema.SPLUNK_TLM_STREAM_QUERY
    cursor = db_conn.cursor()
    cursor.execute("USE %s" % db_name)
    row_num = 0
    for result in results.ResultsReader(do_export_search(search_query, service, '-90d')):
        if isinstance(result, dict) and len(result) == 18:
            values = tuple(result.values())
            cursor.execute("INSERT INTO tlm_stream_data_table VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", values)
            row_num += 1
            sys.stdout.write("\rProcessed %s rows" % row_num)
            sys.stdout.flush()
    db_conn.commit()
    print("\r")

def update_trk_stream_data(db_name, db_conn, service):
    print("Updating trk_stream_data_table (accountability data for tracking streams)")
    search_query = schema.SPLUNK_TRK_STREAM_QUERY
    cursor = db_conn.cursor()
    cursor.execute("USE %s" % db_name)
    row_num = 0
    for result in results.ResultsReader(do_export_search(search_query, service, '-90d')):
        if isinstance(result, dict) and len(result) == 15:
            values = tuple(result.values())
            cursor.execute("INSERT INTO trk_stream_data_table VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", values)
            row_num += 1
            sys.stdout.write("\rProcessed %s rows" % row_num)
            sys.stdout.flush()
    db_conn.commit()
    print("\r")

def populate_db(db_name, db_conn, service):
    update_sc_list(db_name, db_conn, service)
    update_tlm_stream_data(db_name, db_conn, service)
    update_trk_stream_data(db_name, db_conn, service)

if __name__ == '__main__':
    db_cred = get_db_credentials()
    splunk_cred = get_splunk_credentials()
    DB_USER = db_cred['user']
    DB_PASS = db_cred['pass']
    DB_HOST = config.DB_HOST
    DB_PORT = config.DB_PORT
    DB_NAME = schema.DB_NAME
    DB_PATH = config.DB_PATH
    DB_DUMP_CMD = 'mysqldump'

    if not os.path.exists(DB_PATH):
        os.makedirs(DB_PATH)
    os.chdir(DB_PATH)

    db_conn = mariadb.connect(
        user=db_cred['user'],
        password=db_cred['pass'],
        host=config.DB_HOST,
        port=config.DB_PORT,
    )

    try:
        splunk_service = client.connect(
            host=config.SPLUNK_HOST,
            port=config.SPLUNK_PORT,
            username=splunk_cred['user'],
            password=splunk_cred['pass'],
            app=config.SPLUNK_APP
        )
    except AuthenticationError:
        print(f'Splunk authentication error.')
        sys.exit(1)

    print(f"Exporting {DB_NAME} sql dump")
    dump_tar(DB_NAME, DB_DUMP_CMD, DB_USER, DB_PASS)
    print(f"Dropping current {DB_NAME} db")
    drop_db(DB_NAME, db_conn)
    print(f"Initializing new {DB_NAME} db")
    initialize_db(DB_NAME, db_conn)
    print(f"Populating {DB_NAME} db")
    populate_db(DB_NAME, db_conn, splunk_service)

    db_conn.close()
