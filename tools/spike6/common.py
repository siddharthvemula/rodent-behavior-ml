"""Spike 6 (docs/tracking_spike6_gates.md): the fixed lists and paths."""
from pathlib import Path

ATTACK_IDS = ("148382937", "193645959", "329207849", "811519784", "1266015456", "1574549259",
              "1613426084", "1700300193", "1737795006", "2116375223")
NO_ATTACK_IDS = ("2161338", "29275550", "53935139", "262394522", "620922286")
TEST_IDS = ATTACK_IDS + NO_ATTACK_IDS
TRIAL_IDS = ("1622370886", "1624285452")  # training videos, used only to try the wrapper and the check
WORK = Path.home() / "rodent_spike6"
MAIN = Path("/Users/siddharthvemula/projects/rodent-behavior-ml")
WEIGHTS = Path.home() / "rodent_c_data/model_c.pt"
WEIGHTS_SHA256 = "30cba53fc9c1b25ce25b190bf954125b5eebd65b2bd2b59cfad919e30e12070b"
TOOL = WORK / "tool_e8d5586"  # `git archive e8d5586 tools/video_to_keypoints backend ml`
