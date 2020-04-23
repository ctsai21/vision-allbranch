import math
import random
from threading import Thread
from time import sleep, monotonic, time

class SpacecraftThread(Thread):
    """
    Thread to generate data for a single spacecraft
    """
    def __init__(self, event, scid, thread_interval, controller):
        Thread.__init__(self)
        self.thread_interval = thread_interval
        self.stopped = event
        self.scid = scid
        self.controller = controller

    def run(self):
        while not self.stopped.wait(self.thread_interval):
            self.update_spacecraft()
        print("'%s' thread stopped!" % (self.scid))

    def update_spacecraft(self):
        """Add data to spacecraft"""
        t = monotonic()
        t2 = time()
        y = 2*math.sin(t/10) + random.uniform(-1, 1)
        y2 = 2*math.cos(t/10) + random.uniform(-1, 1)
        self.controller.add_rt_data(self.scid, [t2, y])
        self.controller.add_telem_data(self.scid, [t2, y2])
        print("Added data to spacecraft '%s'." % (self.scid))