# Strict replacement artwork contract (Build 94)

Do not promote the Build 85–93 diagnostic composites. They start from the dressed Beginner sprite, and are NOT actual detachable clothing. CI passes on those diagnostics do not authorize the equipment screen or Home.

New transparent independent RGBA layers share the 482 × 498 canvas and identical anatomy/pivot. The neutral base has modest fitted undergarments, face/hair, arms and legs, no equipment, and excludes the separate hands. Provide neutral relaxed and gripping hand sprites. Provide independent armor (complete torso and trousers, no embedded cape, glove, boot or weapon), cape (including its own neck fabric, no torso), headgear (no hair baked into the helmet), boots, gloves (complete hands and cuffs in both relaxed and gripping poses), and weapon. There are 40 catalog IDs: 7 × 5 plus 5 hats. Seven extra glove pose files and three base/hand files make 50 required image paths. No accessories. Preserve approved set artwork/design and starter character creation screen; do not extract a whole dressed hero as the neutral base.

Draw back to front: selected cape, neutral body, selected armor, selected boots, selected headgear, selected weapon, selected glove/neutral hands with correct weapon grip pose. A slot has at most one selected item; empty slots draw no equipment. Never use a full set preview or a previous equipped image as fallback. Additional rigging/occlusion refinements may be needed to achieve the approved visual target.

Art acceptance requires all independent assets, user-approved visual evidence, real Android A→B→empty→A tests for each slot (including correct concealed body and no old material), all full/mixed sets, matching original Beginner screen, grip validation, save/load, performance and physical-device testing. Only then add the approval marker and enable the strict renderer release gate. Missing artwork is a release blocker, not a successful replacement certification.


## Build 102 clarification — paired cape layers
A single selected cape owns two independent physical files: its back fabric and front scarf/fastener (`items/<id>_front.webp`). The plan draws the back before the neutral body and the front after the weapon and before hands; removing the cape removes both. No cape front embedded in armor. The production manifest now requires 57 images (previous 50 plus seven front cape layers); still 40 items across six slots, seven sets. This supersedes the original 50-path count above. The release gate remains closed pending complete premium independent art and real visual acceptance.


## Build 110 supersession
The approved direction is Hybrid Modular Rig V2; see docs/HYBRID_RIG_CONTRACT.md in the exported source. V1 remains historical diagnostics only, not a production implementation. Do not promote its overlay art or approval marker.
