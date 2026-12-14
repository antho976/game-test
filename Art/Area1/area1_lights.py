"""Lamps, signs, paper and creepers on the walls. Wall pieces hang on the plane x = 0 and look along +X: yaw 90 on a wall that looks north, -90 south, 0 east, 180 west.
The light of each lamp is in Tools/Editor/area1_light.py, at the same places."""
from area1_kit import *
F = plan.FLOOR
def place():
    p = lambda n, x, y, z, yaw=0, wet=False, **e: put1("Area1" + n, (x, y, z), yaw, wet=wet, **e)
    # the chemist's front
    p("CrossSign", 18.10, -7.33, 3.78, 90, True); p("PosterHours", 19.18, -7.488, 1.42, 90, True); p("PosterC", 22.35, -7.49, 1.45, 90, True); p("PosterC", 10.415, -8.6, 1.5, 0, True); p("PosterA", 17.95, 7.49, 1.35, -90, True)
    # the shop
    p("TubeLamp", 20.6, -15.6, 2.50, 90); p("TubeLampDead", 17.0, -11.4, 2.50, 0); p("TubeLampDead", 24.5, -11.2, 2.50, 180); p("PosterA", 15.25, -16.592, F + 1.2, 90); p("PosterB", 14.35, -16.592, F + 1.2, 90); p("SignStaff", 16.6, -16.592, F + 2.36, 90)
    # the corridor and its rooms
    p("TubeLamp", 22.4, -17.9, 2.35, 90); p("TubeLampDead", 15.9, -22.2, 2.35, 0); p("TubeLampDead", 21.4, -22.5, 2.35, 90); p("ExitSign", 26.4, -25.062, F + 2.40, 90)
    p("CableRun", 21.2, -16.802, F + 1.45, -90); p("CableRun", 18.40, -22.6, F + 1.6, 180); p("PosterB", 24.6, -16.808, F + 1.25, -90); p("SignFire", 19.4, -16.808, F + 1.6, -90); p("SignStaff", 21.6, -18.992, F + 2.34, 90); p("SignVoltage", 13.212, -17.0 - 1.95, F + 1.6, 0)
    p("PosterNote", 22.62, -19.208, F + 1.45, -90); p("PosterMetro", 18.708, -22.4, F + 1.25, 0); p("PosterHours", 24.488, -20.4, F + 1.35, 180); p("SignNoEntry", 25.1, -25.092, F + 1.45, 90)
    # the alley
    p("SignDeliveries", 13.0 - .012, -16.6, 2.45, 180, True); p("SignVoltage", 12.988, -19.55, 1.6, 180, True); p("Ivy", 10.42, -18.3, .9, 0, True); p("CableRun", 12.985, -22.0, 1.7, 180, True)
    # the yard
    p("MastLamp", 19.80, -35.9, 0, 0, True); p("WallLamp", 29.58, -34.4, 2.95, 180); p("WallLamp", 24.95, -25.34, 2.75, -90, True); p("SignDeliveries", 29.585, -36.6, 2.75 + .35, 180); p("SignGas", 25.585, -41.6, 2.3, 180); p("Ivy", 14.4, -25.33, 1.3, -90, True); p("Ivy", 9.215, -44.0, 3.4, 0, True)
    # the passage
    p("WallLamp", 17.22, -51.6, 2.30, 0); p("PosterMetro", 19.785, -48.6, 1.3, 180); p("PosterA", 17.212, -47.4, 1.25, 0); p("PosterD", 19.785, -50.4, 1.45, 180); p("SignNoEntry", 19.785, -55.9, 1.7, 180)
