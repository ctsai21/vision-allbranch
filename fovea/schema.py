DB_NAME = 'fovea'
DB_TLM_STREAM_COLS = 20
DB_TRK_STREAM_COLS = 17
DB_ST_SC_TABLE = "CREATE TABLE IF NOT EXISTS st_sc_list_table(msgSrc VARCHAR(20) PRIMARY KEY, scId VARCHAR(200))"
DB_TLM_STREAM_TABLE = "CREATE TABLE IF NOT EXISTS tlm_stream_data_table(\
    id INT NOT NULL PRIMARY KEY, \
    scId VARCHAR(5), msgSrc VARCHAR(20), dssId VARCHAR(3), equipId VARCHAR(3), vsId VARCHAR(3), vcId VARCHAR(3), pcId VARCHAR(3), \
    dlBand VARCHAR(3), dataType VARCHAR(16), dataRoute VARCHAR(16), dataStartTime VARCHAR(30), msgTime VARCHAR(30), msgType VARCHAR(24), sessionId VARCHAR(20), \
    minLatency VARCHAR(16), avgLatency VARCHAR(16), maxLatency VARCHAR(16), bitRate VARCHAR(16), recordCount VARCHAR(10), notif VARCHAR(10)\
)"
DB_TRK_STREAM_TABLE = "CREATE TABLE IF NOT EXISTS trk_stream_data_table(\
    id INT NOT NULL PRIMARY KEY, \
    scId VARCHAR(5), msgSrc VARCHAR(20), dssId VARCHAR(3), trkType VARCHAR(8), trkSubType VARCHAR(6), trkChanNum VARCHAR(3), \
    dataRoute VARCHAR(16), dataStartTime VARCHAR(30), msgTime VARCHAR(30), msgType VARCHAR(24), sessionId VARCHAR(20), \
    minLatency VARCHAR(16), avgLatency VARCHAR(16), maxLatency VARCHAR(16), bitRate VARCHAR(16), recordCount VARCHAR(10), notif VARCHAR(10)\
)"
DB_ST_SC_INSERT = "INSERT INTO st_sc_list_table VALUES(%s,%s) ON DUPLICATE KEY UPDATE scId=%s"
DB_TLM_STREAM_INSERT = "INSERT INTO tlm_stream_data_table (\
    id, scId, msgSrc, dssId, equipId, vsId, vcId, pcId, dlBand, dataType, dataRoute, dataStartTime, msgTime, msgType, sessionId, \
    minLatency, avgLatency, maxLatency, bitRate, recordCount, notif\
  ) \
  VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
DB_TRK_STREAM_INSERT = "INSERT INTO trk_stream_data_table (\
    id, scId, msgSrc, dssId, trkType, trkSubType, trkChanNum, dataRoute, dataStartTime, msgTime, msgType, sessionId, \
    minLatency, avgLatency, maxLatency, bitRate, recordCount, notif\
  ) \
  VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"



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

AWS_TLM_STREAM_QUERY_BACKFILL_TIME_RANGE = "SELECT id, accountability FROM dcdAcct.raw_acct WHERE msg_type LIKE 'tlm%Series' AND seriesSfduCount > 0 AND id > %s AND msg_time > %s AND msg_time <= %s ORDER BY msg_time ASC"
AWS_TRK_STREAM_QUERY_BACKFILL_TIME_RANGE = "SELECT id, accountability FROM dcdAcct.raw_acct WHERE msg_type LIKE 'trk%Series' AND seriesSfduCount > 0 AND id > %s AND msg_time > %s AND msg_time <= %s ORDER BY msg_time ASC"