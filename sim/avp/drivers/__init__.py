"""운전자 레지스트리."""
from avp.drivers.human_replay import HumanReplay
from avp.drivers.reference_idm import ReferenceIDM
from avp.drivers.v1_lane_keep import V1LaneKeep
from avp.drivers.v2_frenet import V2Frenet

DRIVERS = {"reference": ReferenceIDM, "v1": V1LaneKeep, "v2": V2Frenet, "human": HumanReplay}
