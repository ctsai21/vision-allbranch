DB_NAME = 'fovea'
DB_ST_SC_TABLE = "CREATE TABLE IF NOT EXISTS st_sc_list_table(msgSrc VARCHAR(20) PRIMARY KEY, scId VARCHAR(200))"
DB_TLM_STREAM_TABLE = "CREATE TABLE IF NOT EXISTS tlm_stream_data_table(\
    scId VARCHAR(4), msgSrc VARCHAR(20), dssId VARCHAR(3), equipId VARCHAR(3), vsId VARCHAR(3), vcId VARCHAR(3), pcId VARCHAR(3), \
    dlBand VARCHAR(3), dataType VARCHAR(16), dataRoute VARCHAR(16), dataStartTime VARCHAR(30), msgTime VARCHAR(30), msgType VARCHAR(24), \
    minLatency VARCHAR(16), avgLatency VARCHAR(16), maxLatency VARCHAR(16), bitRate VARCHAR(16), recordCount VARCHAR(10)\
)"
DB_TRK_STREAM_TABLE = "CREATE TABLE IF NOT EXISTS trk_stream_data_table( \
    scId VARCHAR(4), msgSrc VARCHAR(20), dssId VARCHAR(3), trkType VARCHAR(8), trkSubType VARCHAR(6), trkChanNum VARCHAR(3), \
    dataRoute VARCHAR(16), dataStartTime VARCHAR(30), msgTime VARCHAR(30), msgType VARCHAR(24), \
    minLatency VARCHAR(16), avgLatency VARCHAR(16), maxLatency VARCHAR(16), bitRate VARCHAR(16), recordCount VARCHAR(10)\
)"

SPLUNK_SC_QUERY = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log' \
    + ' | stats values(scId) as scId by msgSrc'
SPLUNK_TLM_STREAM_QUERY = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log' \
    + ' | rex field=_raw "<dasMsg>\\n\\W*<(?<msgType>\\w+)>"' \
    + ' | where !like(msgType,"%End") and like(msgType,"tlm%Series")' \
    + ' | eval EndTime = strptime(trim(replace(seriesEndTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
    + ' | eval StartTime = strptime(trim(replace(seriesStartTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
    + ' | eval seriesInterval=EndTime-StartTime' \
    + ' | eval bitRate=(seriesBytes*8)/seriesInterval' \
    + ' | eval minLatency=seriesMinLatency' \
    + ' | eval avgLatency=seriesAvgLatency' \
    + ' | eval maxLatency=seriesMaxLatency' \
    + ' | eval recordCount=seriesSfduCount' \
    + ' | table scId msgSrc dssId equipId vsId vcId pcId dlBand dataType dataRoute dataStartTime msgTime msgType' \
    + ' minLatency avgLatency maxLatency bitRate recordCount' \
    + ' | dedup scId msgSrc dssId equipId vsId vcId pcId dlBand dataType dataRoute dataStartTime msgTime' \
    + ' | where like(scId,"%") and like(msgSrc,"%")' \
    + ' | sort msgTime'
SPLUNK_TRK_STREAM_QUERY = 'search index="dsn_dcd" AND sourcetype=dcd_acct_log' \
    + ' | rex field=_raw "<dasMsg>\\n\\W*<(?<msgType>\\w+)>"' \
    + ' | where !like(msgType,"%End") and like(msgType,"trk%Series")' \
    + ' | eval EndTime = strptime(trim(replace(seriesEndTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
    + ' | eval StartTime = strptime(trim(replace(seriesStartTime, "T", " ")), "%Y-%m-%d %H:%M:%S.%N")' \
    + ' | eval seriesInterval=EndTime-StartTime' \
    + ' | eval bitRate=(seriesBytes*8)/seriesInterval' \
    + ' | eval minLatency=seriesMinLatency' \
    + ' | eval avgLatency=seriesAvgLatency' \
    + ' | eval maxLatency=seriesMaxLatency' \
    + ' | eval recordCount=seriesSfduCount' \
    + ' | table scId msgSrc dssId trkType trkSubType trkChanNum dataRoute dataStartTime msgTime msgType' \
    + ' minLatency avgLatency maxLatency bitRate recordCount' \
    + ' | dedup scId msgSrc dssId trkType trkSubType trkChanNum dataRoute dataStartTime msgTime' \
    + ' | where like(scId,"%") and like(msgSrc,"%")' \
    + ' | sort msgTime'