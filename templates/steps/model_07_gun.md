# Model: gun

The brief keeps the gun: do nothing and say "gun kept".
Otherwise copy the hero's gun mesh into the collection `lane_b`, mark all faces of the original as `drop`, and change the copy after the gun
images of the brief: low-poly and clean, same bones, attachments and muzzle point.
Start from `tools/names.py latest --series b --step region` (the plan file if there is none, or if the plan file is
newer by file date and gives model_b no body region), save with `names.py blend --series b --step region_gun`.

Report: front, both sides and back next to the gun images, and one render of the hero holding it.
