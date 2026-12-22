"""Small native animation primitives. All levels come from measured state."""
from math import sin,cos,pi
from time import monotonic
from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtGui import QPainter,QColor,QPen,QFont
from PySide6.QtWidgets import QWidget

def audio_levels(samples,count=32,sensitivity=55):
    """Contrast over a multi-second window, with quiet-level gate and headroom.

    These are time-domain peak levels, not frequency bins. A constant input
    produces a small steady trace, a beat produces a larger excursion.
    """
    values=[max(0.,min(1.,float(x))) for x in samples][-110:]
    if not values:return [0.]*count
    ordered=sorted(values)
    p=lambda q:ordered[round((len(ordered)-1)*q)]
    low=p(.18);high=p(.90)
    ref=max(.035,high*1.12)
    span=max(.012,high-low,ref*.045)
    gain=(max(0,min(100,sensitivity))/100)**.85
    def level(v):
        if v<=.0003:return 0.
        raw=min(1.,v/ref)**1.65
        contrast=min(1.,max(0.,(v-low)/span))**1.25
        gate=min(1.,v/.035)**.70
        return min(1.,gain*gate*(.14*raw+.80*contrast))
    return ([0.]*count+[level(v) for v in values])[-count:]

# Compatibility name retained for the dashboard.
from ui.bluetooth_visual import BluetoothSummary as BluetoothOrbit
