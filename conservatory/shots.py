"""Nine views of one day: 15 July (lotus season). Times are EDT; the sun is placed by sun.py.
cam / tgt in feet, building frame. glow = strength of the lamps under glass."""
DOY = 196
SHOTS = [
 dict(id=1, key='first_light', time=5+10/60, title='First light', where='From the lower lawn', cam=(226,-62,-.5), tgt=(0,47,56), lens=31, glow=1.),
 dict(id=2, key='sunrise', time=5+58/60, title='Sunrise on the axis', where='The east front', cam=(186,0,4.5), tgt=(0,0,43), lens=30, glow=.3),
 dict(id=3, key='corner_house', time=8+20/60, title='Curved glass', where='The south corner house', cam=(84,-322,5.), tgt=(1,-205,25), lens=27, glow=0),
 dict(id=4, key='lotus_morning', time=10+20/60, title='Lotus open', where='North pool, looking to the dome', cam=(-91,163,5.8), tgt=(-26,64,23), lens=21, glow=0),
 dict(id=5, key='noon_plan', time=12+58/60, title='Solar noon', where='The whole range from the air', cam=(-455,-215,330), tgt=(-66,-4,0), lens=32, glow=0),
 dict(id=6, key='under_dome', time=15.5, title='Under the palms', where='Inside the Palm Dome', cam=(13,-10,6.), tgt=(-9,8,40), lens=15, glow=0),
 dict(id=7, key='water_garden', time=18.0, title='Long light', where='South pool and the court range', cam=(-48.5,-69.5,7.2), tgt=(-120,-150,12), lens=25, glow=0),
 dict(id=8, key='sunset', time=19+52/60, title='Last sun', where='The court from the west', cam=(-206,-3,6.), tgt=(0,1,39), lens=30, glow=.35),
 dict(id=9, key='night', time=21+4/60, title='Lit from within', where='Palm Dome over the south pool', cam=(-90.5,-162,4.2), tgt=(-24,-62,18.5), lens=21.5, glow=1.),
]
