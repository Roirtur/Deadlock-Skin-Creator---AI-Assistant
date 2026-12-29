# Model: line up the views and make a plan

Start from the setup file. Put the reference views in as locked planes, lined up with the hero's height and outline
(orthographic-registration). A view is missing: use the hero's own shape for it and say so.
Split the design into body regions (source-part-segmentation), leaving out what the concept doesn't change: head and helmet; torso and
collar; shoulders, arms and hands; legs and feet; waist and cloth; extra parts (wings, halo, tentacles...). The gun has its own step.
Write plan.md: per region its parts, the hero mesh each one replaces, the method (KEPT, LAYERED, RIGID or NEW, see docs/model.md) and a
triangle budget next to the original's.
Give the regions to the two modelers so that parts that touch stay with the same one and both have about the same work. The other
modeler also makes the gun, so give model_b a bit less:
`tools/steps.py regions "head and helmet=model_a" "torso and collar=model_a" "legs and feet=model_b" ...`
After a fix of the plan, run it again with all regions. Without it this step can't be finished. Nothing of the body changes, only the gun: one region
named after the smallest part that touches the gun.
Write down where the two halves meet (which edge loop, at which height), so both build to the same border.
Save a new work file (`tools/names.py blend --step plan`). Don't model anything yet.

Report: front, side and back overlays of the views on the hero, and the plan in a few lines.
