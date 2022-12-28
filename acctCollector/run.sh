#!/bin/bash


APPDIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"

echo "Starting acct collector for env $1..."
java -jar $APPDIR/dist/acctCollector.jar $1
