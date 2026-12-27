# Licences of the motion models

Checked in the files that are installed on this PC (December 2026). Nothing of the models themselves is in the game or in this repository: only motions made with them.

| Part | Licence | Used | Meaning for the game |
|---|---|---|---|
| Kimodo-SOMA-RP-v1.2 (weights, NVIDIA) | NVIDIA Open Model License (version of 24 October 2025), `LICENSE` next to the weights | yes | "Models are commercially usable." "NVIDIA does not claim ownership to any outputs generated using the Models." The model card says it is ready for commercial use and names game animation as a use. |
| Training data of that model | proprietary Bones Rigplay 1 motion capture (Bones Studio), bought by NVIDIA; no personal data according to the model card | - | not distributed, only the model's output is used |
| SOMA skeleton (30 joints) | part of the Kimodo source, Apache 2.0 | yes, only the 30 rest positions (`soma30_rest.npy`) | free with notice |
| Kimodo source code | Apache 2.0 | run unchanged, not copied | free |
| Llama 3 8B Instruct + LLM2Vec (text encoder) | Meta Llama 3 Community License; LLM2Vec MIT | only to turn our prompts into vectors on this PC | nothing of Llama is distributed with the game; the vectors stay in `_raw` (not in git) |
| Kimodo-SMPLX-RP | NVIDIA R&D (research) licence, SMPL-X body model non-commercial | **no** | must not be used; it is not installed |
| MotionBricks (ONNX weights) | NVIDIA Open Model Agreement, commercial use allowed | no: Kimodo did everything; its runtime would first have to build TensorRT plans, and its sample poses may not be used | - |
| MotionBricks sample motions and the smart primitives made from them | NVIDIA Sample Data Evaluation License | **no** | only for tests, must not go into a game |
| Kimodo demo example motions | part of the Apache 2.0 repository | only to test the retargeting | none of them is in the game |

Hints from the NVIDIA Open Model License: we are responsible for the outputs; if the model itself were ever distributed, the licence text and the notice "Licensed by NVIDIA Corporation under the NVIDIA Open Model License" would have to go with it (not our case).
