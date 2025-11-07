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
    (generic interfaces for detectors, counters, and motors)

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

1.  Install git and configure it with your Github username and email.
    Typically, git will already be installed on the system,
    and the configuration is accomplished by a couple simple commands: 

        $ git config --global user.name <your-github-username>
        $ git config --global user.email <your-email>

    Note that the --global flag sets the configuration for your login,
    not the entire host system.
    Using a --local flag there would set the configurations 
    just for one repository.

    Detailed instructions:

        - Installation:
        https://git-scm.com/book/en/v2/Getting-Started-Installing-Git

        - Configuration:
        https://git-scm.com/book/ms/v2/Getting-Started-First-Time-Git-Setup

2.  Set up repository access for your development host.
    Generate a SSH key and upload it to your Github account,
    or generate a PAT and add it to your development host.
    This will allow you to use git commands against Github without entering your Github password.
    The computer holding the SSH key gains access to your Github account, so do not do this from a shared host.
    Typical procedure: 

        $ ssh-keygen
        (accept default options unless you want to protect your private key)

        $ cat ~/.ssh/id_rsa.pub
        (copy the key to your clipboard)

    Log into Github, go to your account, browse to SSH and GPG keys,
    add a key, paste the key from your clipboard,
    fill out the description and submit.
    You should now be able to use git CLI from this host without authenticating.

    If your host arrangement doesn't allow SSH for some reason (e.g. read-only filesystem, firewall),
    you can set up a PAT to use HTTP access without authentication. 
    Log into Github, browse to Settings, Developer Settings, Personal Access Tokens, Tokens (classic).
    Generate a token with the appropriate scope and copy it to the clipboard.

    Configure git to store your PAT: 

        $ git config --global credential.helper store

    Move on to the next step and clone the repository, providing the PAT as a password.
    The PAT will now be stored in ~/.git-credentials- you can get it from here later to re-use it elsewhere,
    but also beware that this is a password for your Github account in plain text,
    so you should only do this on your own user account.
    If you are using a generic shared account (e.g. specadm),
    you should also use a generic Github account (e.g. msdcomputing).

    Detailed instructions:

        - SSH:
        https://docs.github.com/en/authentication/connecting-to-github-with-ssh/adding-a-new-ssh-key-to-your-github-account?tool=webui

        - PAT:
        https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens


3.  Clone the repository to your local machine.

    `$ cd my/code/working/directory`

    - SSH:
    `$ git clone git@github.com:slaclab/SSRL_Bluesky.git`

    - HTTP/PAT:
    `$ git clone https://github.com/slaclab/SSRL_Bluesky.git`

    This should create a new directory called `SSRL_Bluesky`.
    If the system is unable to reach Github,
    you may need to tell it where to find the HTTP proxies.
    Create a git configuration file at ~/.gitconfig, 
    and add the following text to it
    (if your HTTP proxies do not live at these addresses,
    check with your system administrator to get the right addresses). 

        [http]
    	    proxy = http://134.79.44.163:3128
        [https]
    	    proxy = http://134.79.44.163:3128


4.  Set up your Python development environment.

    Check your Python version. Ideally you will be using at least 3.10,
    which is the native Python for Ubuntu 22.04. 

        $ python3 --version

    Then, install virtual environments.

        $ sudo apt install python3-venv 

    Create a new virtual environment and activate it.

        $ python3 -m venv venv_bluesky
        $ source ./venv_bluesky/bin/activate

    As you continue to use this repository,
    make sure to active the virtual environment,
    especially when installing Python libraries.
    The virtual environment will isolate your system Python libraries
    to protect them from unintentional changes.

5.  Install Bluesky and supporting tools.
    This section mostly follows the Bluesky tutorial procedure at
    https://blueskyproject.io/bluesky/main/tutorial.html.

    Install Bluesky and supporting tools: 

        $ pip install --upgrade bluesky ophyd databroker matplotlib pyqt5 ipython pyepics

    A requirements.txt file has been established for the same purpose.
    It can be used by: 

        $ pip install -r SSRL_Bluesky/requirements.txt

    Try starting ipython with interactive plots: 

        $ ipython --matplotlib=qt5

    This may fail with a message about failing to load Qt platform plugin xcb.
    In that case, install xcb and supporting libraries: 

        $ sudo apt install libxcb-xinerama0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-shm0 libxcb-util1 libxcb-xfixes0 libxcb-xkb1 libxkbcommon-x11-0

    Test the ipython launch again to make sure it works.

    Install the virtual environment as an ipython kernel so that it can be used in ipython and jupyter: 

        $ pip install ipykernel
        $ pip install jupyter notebook
        $ ipython kernel install --user --name=venv_bluesky --display-name "Python (bluesky)"

    Test launching a Jupyter notebook and setting the kernel to "Python (bluesky)".

        $ jupyter notebook

    If there are issues opening the GUI remotely,
    the XAUTHORITY environment variable may need to be specified: 

        $ export XAUTHORITY=$HOME/.Xauthority

    After this, Jupyter should open a web browser as usual.

6.  Install this repository as an editable Python package. 

        $ cd SSRL_Bluesky
        $ pip install -e .

    The editable installation will allow you to adjust plans and devices in real time,
    without having to reinstall the package.

7.  Install the dependencies for your specific beam line. 

        $ cd SSRL_Bluesky/BL17_2/
        $ pip install -r requirements.txt

    Also, check the README file for your specific beam line
    for any additional setup instructions.
    When that is done, you should be able to launch a notebook, 
    configure it to use the bluesky-instrumented kernel,
    and use it to run Bluesky plans.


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

