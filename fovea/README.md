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

Starting the server
-------------------
To run the backend, run the following:

```
./run.sh
```
