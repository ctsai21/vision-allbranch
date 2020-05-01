import re
import splunklib.results as results
from threading import Thread
from time import sleep

class SpacecraftListThread(Thread):
    """
    Thread to generate data for a single spacecraft
    """
    def __init__(self, event, service, thread_interval, controller):
        Thread.__init__(self)
        self.thread_interval = thread_interval
        self.stopped = event
        self.service = service
        self.controller = controller
        self.search_query = "search index=dsn_dcd earliest=-30d | " \
            + "stats values(scId) as scId by msgSrc"

    def run(self):
        while not self.stopped.wait(self.thread_interval):
            self.update_sc_list()
        print("'%s' thread stopped!" % ('sclist'))

    def update_sc_list(self):
        job = self.service.jobs.create(self.search_query, exec_mode="normal")
        while True:
            while not job.is_ready():
                pass
            if job['isDone'] == '1':
                break
            sleep(2)
        for result in results.ResultsReader(job.results()):
            stid = re.sub(r'.*\@', '', result['msgSrc'])
            self.controller.update_station_data(stid, 'scid', result['scId'])
            print("Updated data for station '%s'." % stid)
        job.cancel()