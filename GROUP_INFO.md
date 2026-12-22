# Team information

- **Team ID:** Team 2A
- **Topic:** CRPA – Adaptive Beamforming for GNSS Anti-Jamming
- **Current interface version:** Baseline Interface v1.0
- **Contact person:** To be assigned

## Members

| Name | Student ID | Main responsibility | GitHub username |
|---|---|---|---|
| Trương Tuấn Kiệt | 202414631 | System Model & Antenna Array | Kiet1811 |
| Nguyễn Lâm Tuấn Linh | 202414637 | Data Generator & Dataset Validation | NguyenLTLinh |
| Bùi Quỳnh Hoa | 202414627 | Adaptive Beamforming Algorithm | hoaquynhbui |
| Nguyễn Thế Hải | To be updated | Evaluator, Testing & Visualization | To be updated |

## Initial task allocation

This is only the initial plan. Record all changes in the work log.

| Area | Person responsible | Collaborators |
|---|---|---|
| **Data generator** – Develop CW, CHIRP and COMPOSITE signal generators; generate Gaussian noise; construct scenarios; generate Baseline and Advanced datasets; save inference, ground truth and metadata; validate dataset structure, data types, signal power and JNR. | Nguyễn Lâm Tuấn Linh | Bùi Quỳnh Hoa, Trương Tuấn Kiệt |
| **Algorithm** – Implement covariance matrix calculation, diagonal loading and baseline MVDR; develop Robust MVDR and adaptive diagonal loading; calculate beamforming weights and output signals; test algorithm performance across different waveforms, JNR levels and jammer directions. | Bùi Quỳnh Hoa | Nguyễn Thế Hải |
| **Evaluator/testing** – Implement performance metrics; evaluate jammer and background noise power, INR improvement, null depth and latency; evaluate SINR when desired signal is available; perform dataset validation, algorithm testing, batch evaluation and cross-evaluation; generate performance plots and comparison results. | Nguyễn Thế Hải | All members |
| **Documentation/demo** – Maintain project documentation; prepare system model, dataset and algorithm descriptions; update README and GROUP_INFO; document AI usage; develop and maintain the educational website; integrate simulation results and visualizations; prepare the final report, presentation slides and project demonstration. | Trương Tuấn Kiệt | All members |