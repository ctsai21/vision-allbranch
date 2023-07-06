fovea
=====

fovea is the *Backend for Frontend* (BFF) for the Vision web client. Its job is
to access generic services like Splunk to retrieve data needed for Vision. This
pattern allows us to improve performance and present the web client with a more
usable API.

Installation
------------
Before installing fovea, you need:
- Python 3
- Python 3 header files, static library and dev tools (`yum install python3-devel` or `apt-get install python3-dev`)
- a C compiler (`yum install gcc`)

To install fovea dependencies, run the following in the `fovea` directory:

```bash
pip install -r requirements.txt
```

Fovea consumes raw data from Splunk and stores it in MariaDB.

To install MariaDB server with apt:

```bash
sudo apt update
sudo apt install mariadb-server
```

To install MariaDB server with yum, follow official documentation [here](https://mariadb.com/kb/en/yum/).
Quick summary of how this was done on vision server:
1. Setup MariaDB repo (might not be necessary, but was done): 
```
curl -sS https://downloads.mariadb.com/MariaDB/mariadb_repo_setup | sudo bash
```
2. Install MariaDB server, and connector packages: 
```
sudo yum install MariaDB-server MariaDB-shared MariaDB-devel
```
3. Run MariaDB services: 
```
systemctl start mariadb
systemctl enable mariadb
```
4. Configure Password:
```
/usr/bin/mysql_secure_installation
```

NOTE: Anonymous users and remote root login were disabled, test table deleted as well



To install MariaDB server in OSX, you will need [Homebrew](https://brew.sh/).
Follow official documentation [here](https://mariadb.com/kb/en/installing-mariadb-on-macos-using-homebrew/).

In all installation cases, run the following to set a password for the root user:

```bash
sudo mysql_secure_installation
```

Note the password, which will be used later to set up a `db_credentials.txt` file.

### Deployment
The following instructions are for deployment on CentOS7 / RHEL7:
1. Install the `fovea` directory to `/usr/share/vision/fovea`.
2. Create the `vision` user (`sudo useradd vision`).
3. Copy `fovea.service` to `/etc/systemd/system/`.
4. Enable the service:
   ```bash
   $ sudo systemctl daemon-reload
   $ sudo systemctl enable fovea.service

#### AWS DB credentials
To have fovea start without needing to manually enter the AWS DB password,
create a file in the `fovea` directory called `aws_db_credentials.txt` and enter
the username as the first line and password as the second line (make sure to
restrict read/write access to this file).

#### DB credentials
In order for fovea to connect to MariaDB, you must set up a `db_credentials.txt`
file in the `fovea` directory.  Enter `root` as the first line and the password
created in the MariaDB install steps as the second line (make sure to restrict
read/write access to this file).

Migrating the DB
-------------------
In order to build the MariaDB tables and populate historical data from the AWS DB,
the following should be run at least once before starting the fovea server:

```
python3 migrate_db.py
```

Starting the server
-------------------
To run the backend, run the following:

```
./run.sh
```
