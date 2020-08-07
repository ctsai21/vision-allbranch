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

### Deployment
The following instructions are for deployment on CentOS7 / RHEL7:
1. Install the `fovea` directory to `/usr/share/vision/fovea`.
2. Create the `vision` user (`sudo useradd vision`).
3. Copy `fovea.service` to `/etc/systemd/system/`.
4. Enable the service:
   ```bash
   $ sudo systemctl daemon-reload
   $ sudo systemctl enable fovea.service

#### Splunk credentials
To have fovea start without needing to manually enter the Splunk password,
create a file in the `fovea` directory called `splunk_credentials.txt` and enter
the username as the first line and password as the second line (make sure to
restrict read/write access to this file).

Starting the server
-------------------
To run the backend, run the following:

```
./run.sh
```
