"""Solar position (NOAA short algorithm) for the conservatory, 40.8639 N 73.8819 W."""
import math
LAT, LON, AZ_Y = 40.8639, -73.8819, -32.33   # AZ_Y: true bearing of the model's +y axis
def sun(doy, clock_edt):
    """Day of year and EDT clock hours -> (elevation, true azimuth) in degrees."""
    g = 2*math.pi/365*(doy-1+(clock_edt-12)/24)
    eq = 229.18*(.000075+.001868*math.cos(g)-.032077*math.sin(g)-.014615*math.cos(2*g)-.040849*math.sin(2*g))
    de = .006918-.399912*math.cos(g)+.070257*math.sin(g)-.006758*math.cos(2*g)+.000907*math.sin(2*g)-.002697*math.cos(3*g)+.00148*math.sin(3*g)
    ha = math.radians((clock_edt*60+eq+4*LON+240)/4-180); la = math.radians(LAT)
    el = math.asin(math.sin(la)*math.sin(de)+math.cos(la)*math.cos(de)*math.cos(ha))
    az = math.atan2(-math.sin(ha)*math.cos(de), math.sin(de)*math.cos(la)-math.cos(de)*math.sin(la)*math.cos(ha))
    e = math.degrees(el); e += 0 if e > 20 else (1.02/math.tan(math.radians(max(e,-1)+10.3/(max(e,-1)+5.11)))/60 if e > -1 else 0)
    return e, math.degrees(az) % 360
def local_dir(el, az):
    a = math.radians(az-AZ_Y); e = math.radians(el)
    return (math.sin(a)*math.cos(e), math.cos(a)*math.cos(e), math.sin(e))
if __name__ == '__main__':
    for h in (5.1,5.6,6,6.4,7,8,9,10.5,13,15.5,18,19,20,20.3,20.6,21,21.5):
        e,a = sun(196,h); print(f'{int(h):02d}:{round(h%1*60):02d}  el {e:6.1f}  az {a:6.1f}  local', [round(x,2) for x in local_dir(e,a)])
