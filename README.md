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
2. Create `fovea` user.
3. Create `fovea/splunk_credentials.txt`. First line should be the Splunk username,
   second line the password. Restrict permissions to the `fovea` user.
4. Install fovea service:
   ```bash
   sudo cp fovea/fovea.service /etc/systemd/system/
   sudo systemctl enable httpd.service
   ```
5. Ensure that only the production URL is listed in `origins` in `fovea/fovea.py`.
6. Set up vhost:
   ```bash
   sudo cp vision.conf /etc/httpd/sites-available/
   sudo ln -s /etc/httpd/sites-available/vision.conf /etc/httpd/sites-enabled/vision.conf
   ```
   Be sure to edit the vhost configuration to only the needed CSP sources.
7. Configure firewall to open the server ports in the correct zone.
