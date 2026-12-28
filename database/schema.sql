CREATE DATABASE IF NOT EXISTS audit_portfolio CHARACTER SET utf8mb4;

USE audit_portfolio;

CREATE TABLE IF NOT EXISTS activity_logs (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	actor VARCHAR(128) NOT NULL, 
	stamp VARCHAR(128) NOT NULL, 
	action VARCHAR(128) NOT NULL, 
	detail JSON NOT NULL, 
	PRIMARY KEY (id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS application_settings (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	organization VARCHAR(128) NOT NULL, 
	thresholds JSON NOT NULL, 
	version INTEGER NOT NULL, 
	PRIMARY KEY (id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS audit_parameters (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	code VARCHAR(128) NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	weight INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS directorates (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(128) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS machines (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	identity_key VARCHAR(255) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (identity_key)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS roles (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(128) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS audits (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	machine_id INTEGER NOT NULL, 
	directorate_id INTEGER NOT NULL, 
	hostname VARCHAR(255) NOT NULL, 
	serial VARCHAR(255) NOT NULL, 
	ip VARCHAR(255) NOT NULL, 
	os VARCHAR(255) NOT NULL, 
	stamp VARCHAR(128) NOT NULL, 
	uploaded VARCHAR(128) NOT NULL, 
	source VARCHAR(128) NOT NULL, 
	metadata_json JSON NOT NULL, 
	snapshot JSON NOT NULL, 
	demo BOOL NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(machine_id) REFERENCES machines (id), 
	FOREIGN KEY(directorate_id) REFERENCES directorates (id) ,
INDEX ix_audits_directorate_id (directorate_id),
INDEX ix_audits_machine_id (machine_id),
INDEX ix_audits_stamp (stamp),
INDEX ix_source_machine_stamp (demo, machine_id, stamp, id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(128) NOT NULL, 
	password VARCHAR(256) NOT NULL, 
	role_id INTEGER NOT NULL, 
	active BOOL NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name), 
	FOREIGN KEY(role_id) REFERENCES roles (id) ,
INDEX ix_users_role_id (role_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_appliedgpo (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_appliedgpo_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_autoplay (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_autoplay_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_connectedshares (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_connectedshares_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_currentuser (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_currentuser_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_errormessages (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_errormessages_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_establishedconnections (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_establishedconnections_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_functionmap (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_functionmap_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_installedprograms (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_installedprograms_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_interfaces (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_interfaces_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_lastupdate (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_lastupdate_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_localadmins (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_localadmins_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_localusers (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_localusers_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_netadapters (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_netadapters_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_openports (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_openports_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_passwordpolicy (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_passwordpolicy_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_portabledevices (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_portabledevices_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_portabledevices2 (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_portabledevices2_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_runningprocesses (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_runningprocesses_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_scheduledtasks (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_scheduledtasks_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_servicestatus (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_servicestatus_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_sharedfolders (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_sharedfolders_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_startupprograms (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_startupprograms_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_status (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_status_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_systeminfo (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_systeminfo_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS aud_timestamps (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	payload JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_aud_timestamps_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS audit_files (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	filename VARCHAR(255) NOT NULL, 
	digest VARCHAR(64) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id), 
	UNIQUE (digest) ,
INDEX ix_audit_files_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS audit_findings (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	parameter_id INTEGER NOT NULL, 
	result VARCHAR(128) NOT NULL, 
	evidence JSON NOT NULL, 
	weight INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id, parameter_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id), 
	FOREIGN KEY(parameter_id) REFERENCES audit_parameters (id) ,
INDEX ix_audit_findings_audit_id (audit_id),
INDEX ix_audit_findings_parameter_id (parameter_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS audit_scores (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	score FLOAT, 
	risk VARCHAR(128) NOT NULL, 
	coverage INTEGER NOT NULL, 
	deducted INTEGER NOT NULL, 
	possible INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_audit_scores_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS generated_letters (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	stamp VARCHAR(128) NOT NULL, 
	options JSON NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ,
INDEX ix_generated_letters_user_id (user_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS generated_reports (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	stamp VARCHAR(128) NOT NULL, 
	options JSON NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ,
INDEX ix_generated_reports_user_id (user_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS review_actions (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	code VARCHAR(128) NOT NULL, 
	owner VARCHAR(128) NOT NULL, 
	due VARCHAR(128) NOT NULL, 
	note VARCHAR(800) NOT NULL, 
	stage VARCHAR(128) NOT NULL, 
	actor VARCHAR(128) NOT NULL, 
	stamp VARCHAR(128) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_review_actions_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS review_checks (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	audit_id INTEGER NOT NULL, 
	checks JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (audit_id), 
	FOREIGN KEY(audit_id) REFERENCES audits (id) ,
INDEX ix_review_checks_audit_id (audit_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS resolution_history (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	finding_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	resolved BOOL NOT NULL, 
	note VARCHAR(1000) NOT NULL, 
	stamp VARCHAR(128) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(finding_id) REFERENCES audit_findings (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ,
INDEX ix_resolution_history_finding_id (finding_id),
INDEX ix_resolution_history_user_id (user_id)
)ENGINE=InnoDB CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS resolutions (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	finding_id INTEGER NOT NULL, 
	resolved BOOL NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (finding_id), 
	FOREIGN KEY(finding_id) REFERENCES audit_findings (id) ,
INDEX ix_resolutions_finding_id (finding_id)
)ENGINE=InnoDB CHARSET=utf8mb4;
