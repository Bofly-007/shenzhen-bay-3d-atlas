"""The park inlet, Houhai residential blocks and the T2 neighbourhood."""
from build_neighbourhoods import build,ROOT,OUT
import coastal_homes,houhai_village,t2_courts,talent_branch

if __name__=='__main__':
    build('25b156a','417e9399a96618be59877cf0c948d057d473d93ccd1bbb1e60db9336eff75ff6',
          ROOT/'dist/courts',OUT/'双曲桥与住宅复核',
          {'village':houhai_village,'homes':coastal_homes,'lakeside':t2_courts},talent_branch)
