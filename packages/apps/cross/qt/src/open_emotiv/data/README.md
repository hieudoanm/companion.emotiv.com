# Bundled validation recordings

`stew_sub12_low.npz` and `stew_sub12_high.npz` are reconstructed excerpts from
the STEW: Simultaneous Task EEG Workload Dataset. The original data were
recorded with a 14-channel Emotiv EPOC headset at 128 Hz.

Source and citation:

- Wei Lun Lim, Olga Sourina, and Lipo Wang. “STEW: Simultaneous task EEG
  workload data set.” _IEEE Transactions on Neural Systems and Rehabilitation
  Engineering_, 26(11):2106–2114, 2018.
- IEEE DataPort:
  https://ieee-dataport.org/open-access/stew-simultaneous-task-eeg-workload-dataset
- MONSTER mirror used for reproducible range-based download:
  https://huggingface.co/datasets/monster-monash/STEW

License:
[Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).
The files are adapted extracts: overlapping 2-second MONSTER windows were
reconstructed into continuous recordings and stored compressed as NumPy arrays.

These prerecorded data are used for software validation and replay. They do not
provide contingent neurofeedback and are not a substitute for live Emotiv input.
