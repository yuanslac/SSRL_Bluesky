# SSRL_Bluesky

A place to curate Bluesky-based workflows for beam line operation and data acquisition.

This is neither the first nor the last place that this will be attempted. 

Proposed directory structure:
- One root-level directory for each beam line
- Second-level directories for every experiment at each beam line
- Third-level directories for every setup variation for each experiment

Proposed code structure:
- Include the main Bluesky orchestration module, of course
- Ensure that any dependencies are also included
- If a dependency is installed rather than included, list it in a requirements.txt file
- Include a README file that explains the code and describes how to use it 

