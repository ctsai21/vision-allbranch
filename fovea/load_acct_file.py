import os
import sys
import time
import tarfile
import mariadb
import errno
import subprocess
import mysql.connector
import xml.etree.ElementTree as etree

from mariadb import IntegrityError
from getpass import getpass
from datetime import datetime, timedelta

import config
import schema

class LoadAcctData:

    def __init__(self, rawAcctFile) -> None:
        self.db_conn = self.__get_db_connection()
        self.db_name = schema.DB_NAME
        self.rawAcctFile = rawAcctFile
        self.tlm_row_num = 0
        self.trk_row_num = 0
        self.tlm_last_id = 0
        self.trk_last_id = 0

    def __get_db_credentials(self):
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

    def __get_db_connection(self):
        """
        Get connection to MariaDB
        """
        cred = self.__get_db_credentials()
        conn = mariadb.connect(
            user=cred['user'],
            password=cred['pass'],
            host=config.DB_HOST,
            port=config.DB_PORT,
        )
        return conn

    def __acct_parse(self, id, element, stream_type):
        result = {}
        #sys.stdout.write("Current XML element: %s\n" % element)
        # for child in element:
        #     sys.stdout.write("Child Tag: %s, child Text: %s\n" % (child.tag, child.text))
        #     element = child

        # Get the start and end time delta
        fmt = "%Y-%m-%dT%H:%M:%S"
        end = datetime.strptime(element.find("seriesEndTime").text, fmt)
        start = datetime.strptime(element.find("seriesStartTime").text, fmt)
        delta = end-start

        diff_sec = delta.total_seconds();

        if diff_sec == 0:
            diff_sec = 60

        result['id'] = str(id)
        result['scId'] = element.find("scId").text
        result['msgSrc'] = element.find("msgSrc").text
        result['dssId'] = element.find("dssId").text
        if stream_type == 'telemetry':
            result['equipId'] = element.find("equipId").text
            result['vsId'] = element.find("vsId").text
            result['vcId'] = element.find("vcId").text
            result['pcId'] = element.find("pcId").text
            result['dlBand'] = element.find("dlBand").text
            if result['dlBand'] == None:
                result['dlBand'] = "U"
            result['dataType'] = element.find("dataType").text
        else:
            result['trkType'] = element.find("trkType").text
            result['trkSubType'] = element.find("trkSubType").text
            result['trkChanNum'] = element.find("trkChanNum").text
        result['dataRoute'] = element.find("dataRoute").text
        result['dataStartTime'] = element.find("dataStartTime").text
        result['msgTime'] = element.find("msgTime").text
        result['msgType'] = element.tag
        result['sessId'] = element.find("sessId").text
        result['seriesMinLatency'] = element.find("seriesMinLatency").text
        result['seriesAvgLatency'] = element.find("seriesAvgLatency").text
        result['seriesMaxLatency'] = element.find("seriesMaxLatency").text
        result['bitRate'] = str(int((int(element.find("seriesBytes").text)*8)/diff_sec))
        result['seriesSfduCount'] = element.find("seriesSfduCount").text
        return result

    def __update_stream_data(self):
        rows = 0
        lastTime = ""
        insert_cmd = ""
        tlm_insert_cmd = schema.DB_TLM_STREAM_INSERT
        trk_insert_cmd = schema.DB_TRK_STREAM_INSERT
        cursor = self.db_conn.cursor(buffered=True)

        cursor.execute("USE %s" % self.db_name)
        rawAcct = etree.parse(self.rawAcctFile)
        root = rawAcct.getroot()
        for child in root:
            series = child[0]
            if (not series.tag.endswith("Series") or series.find("seriesSfduCount").text == "0"):
                continue
            if series.tag.startswith("tlm"):
                stream_type = "telemetry"
                insert_cmd = tlm_insert_cmd
            else:
                stream_type = "tracking"
                insert_cmd = trk_insert_cmd
            rows += 1
            result = self.__acct_parse(rows, series, stream_type)
            #result['notif'] = '1'
            values = tuple(result.values())
            #print("INSERT: cmd:%s vals: %s" %(insert_cmd, values))
            cursor.execute(insert_cmd, values)
            if stream_type == 'telemetry':
                self.tlm_row_num += 1
            else:
                self.trk_row_num += 1
            lastTime = result['msgTime']
            if stream_type == "telemetry":
                if self.tlm_row_num % 100 == 0:
                    self.db_conn.commit()
                    sys.stdout.write(
                        "\rCurrently at time: %s. Processed %s telemetry rows, %s tracking rows" 
                        % (lastTime, self.tlm_row_num, self.trk_row_num)
                    )
                    sys.stdout.flush()
            else:
                if self.trk_row_num % 100 == 0:
                    self.db_conn.commit()
                    sys.stdout.write(
                        "\rCurrently at time: %s. Processed %s telemetry rows, %s tracking rows" 
                        % (lastTime, self.tlm_row_num, self.trk_row_num)
                    )
                    sys.stdout.flush()
        sys.stdout.write(
            "\rCurrently at time: %s. Processed %s telemetry rows, %s tracking rows" 
            % (lastTime, self.tlm_row_num, self.trk_row_num)
        )
        sys.stdout.flush()
        self.db_conn.commit()

    def populate_db(self):
        print("""Updating tlm_stream_data_table and trk_stream_data_table
        (accountability data for telemetry and tracking streams)""")
        self.__update_stream_data()
        print("\r")

if __name__ == '__main__':
    if len(sys.argv) != 2:
        print("Usage: %s <Raw DCD XML Accountibility File>")
        exit(errno.EINVAL)
    loadRawAcct = LoadAcctData(sys.argv[1])
    loadRawAcct.populate_db()
    loadRawAcct.db_conn.close()