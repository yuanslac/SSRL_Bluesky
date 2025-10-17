# SSRL_Bluesky

A place to curate Bluesky-based workflows 
for beam line operation and data acquisition at SSRL.

Free and open-source. See attached 3-clause BSD-like license.


# Repository structure

Root directory contains: 
 - LICENSE
 - README
 - requirements.txt for SSRL_Bluesky package dependencies 
 - setup.py for installing the SSRL_Bluesky package with pip
 - SSRL_Bluesky Python package code directory 

# SSRL_Bluesky Python package structure

- Directories for general-use code:
    (mostly generic interfaces for detectors, counters, and motors)

- One directory for each beam line:
    these should contain whatever code is used
    to orchestrate measurements at the beam line,
    ideally relying on (and contributing back to)
    the generic interfaces in the parent directory.
    These projects are structured according to the preferences
    of the beam line staff that develop them.
    Each project should include a README 
    that describes usage in detail,
    as well as a requirements.txt that 
    installs sufficient dependencies to run
    all of the plans for the beam line. 


# Repository instructions

## Getting started

1. Install git and configure it with your Github username and email.

    - Installation:
    https://git-scm.com/book/en/v2/Getting-Started-Installing-Git

    - Configuration:
    https://git-scm.com/book/ms/v2/Getting-Started-First-Time-Git-Setup

2. (optional) Generate a SSH key and upload it to your Github account.
This will allow you to use git commands against Github without entering your Github password.
The computer holding the SSH key gains access to your Github account, so do not do this from a shared host.

    - https://docs.github.com/en/authentication/connecting-to-github-with-ssh/adding-a-new-ssh-key-to-your-github-account?tool=webui

3. Clone the repository to your local machine.

    `$ cd my/code/working/directory`

    `$ git clone git@github.com:slaclab/SSRL_Bluesky.git`

    This should create a new directory called `SSRL_Bluesky`.


## Committing new code

New code can be committed directly to the `main` branch of the repository.
It should not interfere with any existing work.

1. Make a new directory for your code. 
    For example, if you were committing a new script 
    for GIWAXS at beam line 2-1:
 
    `$ cd SSRL_Bluesky` 

    `$ mkdir 2-1/GIWAXS`

    `$ cd 2-1/GIWAXS`

2. Move or copy all of the code to the new directory.
    Make sure to include all dependencies.
    For dependencies that are installed, 
    create a `requirements.txt` file 
    that contains a list of all required packages.

3. Write a brief `README` about the code and how to use it.
    Any format can be used- `.txt` and `.md` are common choices.

4. Check out the main branch of the repository, 
    then pull in any work that may have happened since you last used it.

    `$ git checkout main`

    `$ git pull` 

5. Stage all code, `README`, and `requirements.txt` (if present), by using the `git add` command.

    `$ git add run_alignment.py README.md alignment_scripts.py requirements.txt`

    If everything in the directory is to be added, you can add the entire current working directory:

    `$ git add .`

    Check that everything has been staged with the `git status` command.

6. Commit the new code, give it a descripitive commit message, and push it.

    `$ git commit -m 'new GIWAXS alignment script for 2-1'`

    `$ git push`


## Editing code

Edits may interfere with existing work, so they should be done off the `main` branch.

1. Finish editing your scripts and test your changes.
    Update `README` and `requirements.txt` files if needed.

2. Pull in any changes that may have occurred, so that your branch is based on the latest `main` commit.
    Create a new branch to isolate your edits from the `main` branch until they have been approved and merged.

    `$ git checkout main` 

    `$ git pull` 

    `$ git branch 2-1_alignment_improvements`

    `$ git checkout 2-1_alignment_improvements`

3. Stage your changes using `git add`.

    `$ git add run_alignment.py alignment_scripts_v2.py README.md`

    Check that everything has been staged with the `git status` command.

4. Commit the changes, attach a descripitive commit message, and push.

    `$ git commit -m 'improved scripts and faster alignment'`

    `$ git push`

5. Log in to Github and create a pull request that would merge your new branch into `main`.

    - https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/creating-a-pull-request

6. Assign the pull request to other users of the script that has been changed,
    or assign it to an administrator of the repository so that they can facilitate the review process.
    When the pull request has been reviewed and approved,
    it may be merged by the reviewer/admin or you can come back and finish the merge yourself.

