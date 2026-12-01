"""운전자 레지스트리."""
from avp.drivers.reference_idm import ReferenceIDM
from avp.drivers.v1_lane_keep import V1LaneKeep

DRIVERS = {"reference": ReferenceIDM, "v1": V1LaneKeep}
