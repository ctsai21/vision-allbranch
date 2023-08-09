/*
Telemetry streams
*/
CREATE TABLE `tlm_stream_info` (
  `id` INT(11) NOT NULL AUTO_INCREMENT,
  `sc_id` SMALLINT UNSIGNED DEFAULT NULL,
  `msg_src` varchar(20) DEFAULT NULL,
  `dss_id` TINYINT UNSIGNED DEFAULT NULL,
  `equip_id` TINYINT UNSIGNED DEFAULT NULL,
  `vs_id` TINYINT UNSIGNED DEFAULT NULL,
  `vc_id` TINYINT UNSIGNED DEFAULT NULL,
  `pc_id` TINYINT UNSIGNED DEFAULT NULL,
  `dl_band` ENUM('*', 'K', 'X', 'S', 'U') DEFAULT NULL,
  `data_type` ENUM('dsntlm', 'dsnacct', 'dsnbcn') DEFAULT NULL,
  `data_route` ENUM('complete', 'expedited', 'cfdp', 'hsf', 'hrll') DEFAULT NULL,
  `data_start_time` DATETIME DEFAULT NULL,
  `msg_time` DATETIME DEFAULT NULL,
  `msg_type` ENUM('tlmCompleteDlvSeries', 'tlmTimelyDlvSeries', 'tlmCapSeries') DEFAULT NULL,
  `session_id` VARCHAR(20) DEFAULT NULL,
  `min_latency` FLOAT(14) DEFAULT NULL,
  `avg_latency` FLOAT(14) DEFAULT NULL,
  `max_latency` FLOAT(14) DEFAULT NULL,
  `bitrate` INT UNSIGNED DEFAULT NULL,
  `record_count` MEDIUMINT UNSIGNED DEFAULT NULL,
  `notif` BOOLEAN DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4

/*
Tracking streams
*/
CREATE TABLE IF NOT EXISTS trk_stream_info(
  `id` INT(11) NOT NULL AUTO_INCREMENT,
  `sc_id` SMALLINT UNSIGNED DEFAULT NULL,
  `msg_src` VARCHAR(20) DEFAULT NULL,
  `dss_id` TINYINT UNSIGNED DEFAULT NULL,
  `trk_type` VARCHAR(8),
  `trk_subtype` ENUM('USRP', 'UCP', 'DCP', 'DSRP', 'ANGLES', 'UPRP', 'DPRP'),
  `trk_chan_num` TINYINT UNSIGNED,
  `data_route` ENUM('complete', 'expedited', 'cfdp', 'hsf', 'hrll') DEFAULT NULL,
  `data_start_time` DATETIME DEFAULT NULL,
  `msg_time` DATETIME DEFAULT NULL,
  `msg_type` ENUM('tlmCompleteDlvSeries', 'tlmTimelyDlvSeries', 'tlmCapSeries') DEFAULT NULL,
  `session_id` VARCHAR(20) DEFAULT NULL,
  `min_latency` FLOAT(14) DEFAULT NULL,
  `avg_latency` FLOAT(14) DEFAULT NULL,
  `max_latency` FLOAT(14) DEFAULT NULL,
  `bitrate` INT UNSIGNED DEFAULT NULL,
  `record_count` MEDIUMINT UNSIGNED DEFAULT NULL,
  `notif` BOOLEAN DEFAULT NULL,
  PRIMARY KEY (`id`)
);

/*
Association table between stations and spacecraft
*/
CREATE TABLE IF NOT EXISTS st_sc_list(
  `msg_src` VARCHAR(20) PRIMARY KEY, -- Should this be dssId or stid?,
  `station_id` VARCHAR(20) PRIMARY KEY, -- Should this be dssId or stid?,
  `sc_id` SMALLINT UNSIGNED DEFAULT NULL
);