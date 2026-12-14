from horticulture import *

inside, garden, earth, stone = flowers(s, bool(shots & {1, 8}))
from palms import *

palmhouse(s, inside, earth, stone)
from spray import *

cascade(s)
from evening import *

photographic(s, 3, bool(shots & {1, 8}))

from arcade import *

arcade(s)
from groves import *

park(s)
if shots & {1, 8}:
    parterre(garden, earth)

from gaslight import *

chandelier(s)
if shots & {1, 8}:
    from south import *

    suburbs(s)
from foundry import *

foundry(s)
if 6 in shots:
    from manners import manners

    manners(s)
if shots & {1, 8}:
    from portico import portico

    portico(s)
    from flight import flight

    flight(s)
