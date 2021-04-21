Vision
======

*Add project description*

Getting started
---------------
Vision consists of a Python 3 backend (fovea) which pulls data from Splunk and
serves it to an Angular frontend.

To run Vision:

1. Follow the instructions in `fovea/README.md` to install and run the backend.
2. Follow the instructions in `Vision/README.md` to install and run the
frontend.

If all goes well, you should be able to navigate to http://localhost:4200/,
open up a spacecraft and see data being displayed.

Deployment
----------

### Server
Deployment has been tested on a Xeon E5-2686 with 15 GiB of RAM running RHEL 7.8.

### Installation
1. Install Vision to `/usr/share/vision`.
2. Create `vision` user.
3. Create `fovea/splunk_credentials.txt`. First line should be the Splunk username,
   second line the password. Restrict permissions to the `vision` user.
4. Install fovea backend:
   ```bash
   python3 -m venv fovea/venv
   pip3 install -r fovea/requirements.txt
   ```
5. Install fovea service:
   ```bash
   sudo cp fovea/fovea.service /etc/systemd/system/
   sudo systemctl enable httpd.service
   ```
6. Ensure that only the production URL is listed in `origins` in `fovea/fovea.py`.
7. Install Vision frontend (make sure you have `node>=10` installed as well as [`yarn`](https://classic.yarnpkg.com/en/docs/install/#centos-stable)):
   ```bash
   cd Vision
   # Install node dependencies
   yarn install
   # Make a production build of Vision
   npm build --prod
   # Set SELinux context of new build
   sudo chcon -R -t httpd_sys_content_t dist/Vision
   ```
8. Set up vhost:
   ```bash
   sudo cp vision.conf /etc/httpd/sites-available/
   sudo ln -s /etc/httpd/sites-available/vision.conf /etc/httpd/sites-enabled/vision.conf
   ```
   Be sure to edit the vhost configuration to only the needed CSP sources.
9. Configure firewall to open the server ports in the correct zone.
10. Restart httpd (`sudo service httpd restart `).

Deploy latest build
----------
Deploy latest build on an already deployed system on AWS VM
1. Stop services (as root)
```
service  httpd stop
service fovea.service stop
```

2. Pull from github/checkout target branch (as user Vision)
```
cd /usr/share/vision/
git checkout master
git pull
```
OR
```
cd /usr/share/vision/
git fetch
git checkout <BRANCH>
```

3. Build (as root)
```
cd /usr/share/vision/Vision/
yarn install
ng build --prod
sudo chcon -R -t httpd_sys_content_t dist/Vision
```

4. Restart Services (as root)
```
service fovea.service start
service httpd start
```

