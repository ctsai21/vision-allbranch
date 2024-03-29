DB_NAME = 'fovea'
DB_TLM_STREAM_COLS = 19
DB_TRK_STREAM_COLS = 16
DB_ST_SC_TABLE = "CREATE TABLE IF NOT EXISTS st_sc_list_table(msgSrc VARCHAR(20) PRIMARY KEY, scId VARCHAR(200))"
DB_TLM_STREAM_TABLE = "CREATE TABLE IF NOT EXISTS tlm_stream_data_table(\
    stream_id INT NOT NULL PRIMARY KEY, \
    scId MEDIUMINT DEFAULT NULL, msgSrc VARCHAR(20), dssId TINYINT UNSIGNED DEFAULT NULL, equipId TINYINT DEFAULT NULL, vsId SMALLINT DEFAULT NULL, vcId SMALLINT DEFAULT NULL, pcId TINYINT DEFAULT NULL, \
    dlBand ENUM('*', 'K', 'Ka', 'X', 'S', 'U', '') DEFAULT NULL, dataType ENUM('dsntlm', 'dsnacct', 'dsnbcn', 'misc', '') DEFAULT NULL, \
    dataRoute ENUM('complete', 'expedited', 'cfdp', 'hsf', 'hrll') DEFAULT NULL, dataStartTime VARCHAR(30), sessionId VARCHAR(20), \
    notif BOOLEAN DEFAULT NULL, INDEX covering_index (scId, msgSrc, dssId, equipId, vsId, vcId, pcId, dlBand, dataType, dataRoute, dataStartTime, sessionId)\
)"

# TODO: optimize msgType to a boolean
DB_TLM_METRICS_TABLE = "CREATE TABLE IF NOT EXISTS tlm_metrics_data_table(\
    acct_id INT NOT NULL PRIMARY KEY, \
    stream_id INT NOT NULL, \
    msgTime DATETIME DEFAULT NULL, msgType ENUM('tlmCompleteDlvSeries', 'tlmTimelyDlvSeries', 'tlmCapSeries') DEFAULT NULL, \
    minLatency DECIMAL(14,3) DEFAULT NULL, avgLatency DECIMAL(14,3) DEFAULT NULL, maxLatency DECIMAL(14,3) DEFAULT NULL, bitRate INT UNSIGNED DEFAULT NULL, recordCount INT UNSIGNED DEFAULT NULL, \
    FOREIGN KEY (stream_id) REFERENCES tlm_stream_data_table(stream_id), INDEX idx_msgTime (msgTime)\
)"
DB_TRK_STREAM_TABLE = "CREATE TABLE IF NOT EXISTS trk_stream_data_table(\
    stream_id INT NOT NULL PRIMARY KEY, \
    scId MEDIUMINT DEFAULT NULL, msgSrc VARCHAR(20), dssId TINYINT UNSIGNED DEFAULT NULL, trkType VARCHAR(8), \
    trkSubType ENUM('USRP', 'UCP', 'DCP', 'DSRP', 'ANGLES', 'UPRP', 'DPRP') DEFAULT NULL, trkChanNum TINYINT UNSIGNED DEFAULT NULL, \
    dataRoute ENUM('complete', 'expedited', 'cfdp', 'hsf', 'hrll') DEFAULT NULL, dataStartTime VARCHAR(30), sessionId VARCHAR(20), \
    notif BOOLEAN DEFAULT NULL, INDEX covering_index (scId, msgSrc, dssId, trkType, trkSubType, trkChanNum, dataRoute, dataStartTime, sessionId)\
)"
DB_TRK_METRICS_TABLE = "CREATE TABLE IF NOT EXISTS trk_metrics_data_table(\
    acct_id INT NOT NULL PRIMARY KEY, \
    stream_id INT NOT NULL, \
    msgTime DATETIME DEFAULT NULL, msgType ENUM('trkCompleteDlvSeries', 'trkTimelyDlvSeries', 'trkCapSeries') DEFAULT NULL, \
    minLatency DECIMAL(14,3) DEFAULT NULL, avgLatency DECIMAL(14,3) DEFAULT NULL, maxLatency DECIMAL(14,3) DEFAULT NULL, bitRate INT UNSIGNED DEFAULT NULL, recordCount INT UNSIGNED DEFAULT NULL, \
    FOREIGN KEY (stream_id) REFERENCES trk_stream_data_table(stream_id), INDEX idx_msgTime (msgTime)\
)"
DB_ST_SC_INSERT = "INSERT INTO st_sc_list_table VALUES(%s,%s) ON DUPLICATE KEY UPDATE scId=%s"
DB_TLM_STREAM_INSERT = "INSERT INTO tlm_stream_data_table (\
    scId, msgSrc, dssId, equipId, vsId, vcId, pcId, dlBand, dataType, dataRoute, dataStartTime, sessionId, \
    stream_id, notif\
  ) \
  VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
DB_TLM_METRICS_INSERT = "INSERT INTO tlm_metrics_data_table (\
    acct_id, msgTime, msgType, \
    minLatency, avgLatency, maxLatency, bitRate, recordCount, stream_id\
  ) \
  VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)"
DB_TRK_STREAM_INSERT = "INSERT INTO trk_stream_data_table (\
    scId, msgSrc, dssId, trkType, trkSubType, trkChanNum, dataRoute, dataStartTime, sessionId, \
    stream_id, notif\
  ) \
  VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
DB_TRK_METRICS_INSERT = "INSERT INTO trk_metrics_data_table (\
    acct_id, msgTime, msgType, \
    minLatency, avgLatency, maxLatency, bitRate, recordCount, stream_id\
  ) \
  VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)"
DB_TLM_STREAM_SEARCH = "SELECT stream_id FROM tlm_stream_data_table \
    WHERE scId = %s AND msgSrc = %s AND dssId = %s AND equipId = %s AND vsId = %s \
    AND vcId = %s AND pcId = %s AND dlBand = %s AND dataType = %s AND dataRoute = %s \
    AND dataStartTime = %s AND sessionId = %s LIMIT 1"
DB_TRK_STREAM_SEARCH = "SELECT stream_id FROM trk_stream_data_table \
    WHERE scId = %s AND msgSrc = %s AND dssId = %s AND trkType = %s AND trkSubType = %s \
    AND trkChanNum = %s AND dataRoute = %s \
    AND dataStartTime = %s AND sessionId = %s LIMIT 1"



SPLUNK_SC_QUERY = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log AND seriesSfduCount > 0' \
    + ' | stats values(scId) as scId by msgSrc'
SPLUNK_TLM_STREAM_QUERY = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log' \
    + ' | rex field=_raw "<dasMsg>\\n\\W*<(?<msgType>\\w+)>"' \
    + ' | where !like(msgType,"%End") and like(msgType,"tlm%Series")' \
    + ' | eval bitRate=round(seriesBytes*8/60)' \
    + ' | rename seriesMinLatency as minLatency' \
    + ' | rename seriesAvgLatency as avgLatency' \
    + ' | rename seriesMaxLatency as maxLatency' \
    + ' | rename seriesSfduCount as recordCount' \
    + ' | rename sessId as sessionId' \
    + ' | dedup scId msgSrc dssId equipId vsId vcId pcId dlBand dataType' \
    + ' dataRoute dataStartTime msgTime msgType sessionId' \
    + ' minLatency avgLatency maxLatency bitRate recordCount' \
    + ' | table scId msgSrc dssId equipId vsId vcId pcId dlBand dataType' \
    + ' dataRoute dataStartTime msgTime msgType sessionId' \
    + ' minLatency avgLatency maxLatency bitRate recordCount' \
    + ' | sort 0 msgTime'
SPLUNK_TRK_STREAM_QUERY = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log' \
    + ' | rex field=_raw "<dasMsg>\\n\\W*<(?<msgType>\\w+)>"' \
    + ' | where !like(msgType,"%End") and like(msgType,"trk%Series")' \
    + ' | eval bitRate=round(seriesBytes*8/60)' \
    + ' | rename seriesMinLatency as minLatency' \
    + ' | rename seriesAvgLatency as avgLatency' \
    + ' | rename seriesMaxLatency as maxLatency' \
    + ' | rename seriesSfduCount as recordCount' \
    + ' | rename sessId as sessionId' \
    + ' | dedup scId msgSrc dssId trkType trkSubType trkChanNum' \
    + ' dataRoute dataStartTime msgTime msgType sessionId' \
    + ' minLatency avgLatency maxLatency bitRate recordCount' \
    + ' | table scId msgSrc dssId trkType trkSubType trkChanNum' \
    + ' dataRoute dataStartTime msgTime msgType sessionId' \
    + ' minLatency avgLatency maxLatency bitRate recordCount' \
    + ' | sort 0 msgTime'





AWS_ST_QUERY = "SELECT DISTINCT(msg_source) FROM dcdAcct.raw_acct WHERE seriesSfduCount > 0 AND msg_time > %s AND msg_time <= NOW()"
AWS_SC_QUERY = "SELECT DISTINCT(scId) FROM dcdAcct.raw_acct WHERE seriesSfduCount > 0 AND msg_source=%s AND msg_time > %s AND msg_time <= NOW()"

AWS_TLM_STREAM_QUERY = "SELECT id, accountability FROM dcdAcct.raw_acct WHERE msg_type LIKE 'tlm%Series' AND seriesSfduCount > 0 AND id > %s AND msg_time <= NOW() ORDER BY msg_time ASC"
AWS_TRK_STREAM_QUERY = "SELECT id, accountability FROM dcdAcct.raw_acct WHERE msg_type LIKE 'trk%Series' AND seriesSfduCount > 0 AND id > %s AND msg_time <= NOW() ORDER BY msg_time ASC"

AWS_TLM_STREAM_QUERY_BACKFILL = "SELECT id, accountability FROM dcdAcct.raw_acct WHERE msg_type LIKE 'tlm%Series' AND seriesSfduCount > 0 AND id > %s AND msg_time > %s AND msg_time <= NOW() ORDER BY msg_time ASC"
AWS_TRK_STREAM_QUERY_BACKFILL = "SELECT id, accountability FROM dcdAcct.raw_acct WHERE msg_type LIKE 'trk%Series' AND seriesSfduCount > 0 AND id > %s AND msg_time > %s AND msg_time <= NOW() ORDER BY msg_time ASC"

AWS_TLM_STREAM_QUERY_BACKFILL_TIME_RANGE = "SELECT id, accountability FROM dcdAcct.raw_acct WHERE msg_type LIKE 'tlm%Series' AND seriesSfduCount > 0 AND msg_time > %s AND msg_time <= %s ORDER BY msg_time ASC"
AWS_TRK_STREAM_QUERY_BACKFILL_TIME_RANGE = "SELECT id, accountability FROM dcdAcct.raw_acct WHERE msg_type LIKE 'trk%Series' AND seriesSfduCount > 0 AND msg_time > %s AND msg_time <= %s ORDER BY msg_time ASC"