## acctCollector
acctCollector is a utility database program for the Vision web client. Its job is
to connect to the MSP message bus, and save messages to a central AWS database for vision to use. This
utlility allows us to completely manage the flow of accountability data from DCD operational hosts to 
Vision, bypassing reliance on third party services like Splunk, which was previously used.

## Installation
Before using acttCollector, you need:
- Java/Openjdk JDK JRE 8

To install fovea dependencies, run the following in the `fovea` directory:
```bash
sudo yum install java-1.8.0-openjdk
```

acctCollector consumes raw data from MSP (Message Bus) and stores it in the central AWS SQL Database. Only one instance of this needs to run globally per environment (test and ops. Dev is also available, but will not be used by default).

## Deployment
The following instructions are for deployment on CentOS7 / RHEL7:
1. Install the `acctCollector` directory to `/usr/share/vision/acctCollector`.
2. Create the `vision` user (`sudo useradd vision`).
3. Copy `acctCollector@.service` to `/etc/systemd/system/`.
4. Enable the services (One for ops, one for test):
   ```bash
   $ sudo systemctl daemon-reload
   $ sudo systemctl enable acctCollector@ops.service
   $ sudo systemctl enable acctCollector@test.service
5. Start the services:
   $ sudo systemctl start acctCollector@ops.service
   $ sudo systemctl start acctCollector@test.service

### AWS DB credentials
To have fovea start without needing to manually enter the Splunk password,
create a file in the `acctCollector` directory called `aws_db_credentials.txt` and enter
the username as the first line and password as the second line (make sure to
restrict read/write access to this file).

### MSP (Message Bus) Credentials
As with the AWS DB credentials, the MSP credentials need to be configured during deployment and updated as necessary. The credential file name varies depending on whether FioranoMQ or RabbitMQ is being used.
#### FioranoMQ:
Create a file for each environment in the `acctCollector` directory, named `msp_<env>_credentials.txt`, where `<env>` is ops, test, or dev.
Enter the username as the first line and password as the second line (make sure to restrict read/write access to this file).
#### RabbitMQ:
Create a file in the `acctCollector` directory named `rabbitmq_credentials.txt`.
Enter the username as the first line and password as the second line (make sure to restrict read/write access to this file).

## Starting the server
To run the backend manually, run the following from the acctCollector directory:

#### FioranoMQ:
```
java -jar dist/acctCollector.jar <ops|test|dev>
```

#### RabbitMQ:
```
java -jar dist/rabbitmqCollector.jar
```
