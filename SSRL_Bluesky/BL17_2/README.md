# Bluesky GIXRD automation toolkit for beam line 17-2

This project provides Bluesky-based workflows 
for grazing incidence X-ray diffraction (GIXRD) experiments at beam line 17-2.

Bluesky plans are launched interactively through IPython notebooks.
Alternatively, an IPython terminal can be used, 
optionally using the startup.py module for setup.

Before using the instructions below, 
go through the installation instructions for SSRL_Bluesky repository,
located at SSRL_Bluesky/README.md.

After Bluesky and its supporting tools are installed,
the following instructions are for setting up
the I/O modules used at 17-2.
A NeXus-formatted file writer and a PostgreSQL-backed tiled app
are used to capture output streams from 17-2 Bluesky plans.

NeXus-formatted file output is provided by the NXWriter from apstools.
Install apstools:

    $ pip install apstools

To set up the PostgreSQL backend for tiled, first install PostgreSQL:

    $ sudo apt install postgresql

Start a psql prompt and set up credentials and databases:

    $ sudo -u postgres psql template1
    template1=# ALTER USER postgres with encrypted password 'dbpassword';

It is recommended to edit /etc/postgresql/<version>/main/pg_hba.conf
to use scram-sha-256 authentication for the postgres user on template1.
This has been overlooked in testing, to no immediate detriment.
The config line would read something like this:

    hostssl template1       postgres        192.168.1.1/24        scram-sha-256

Then, restart postgres service: 

    $ sudo systemctl restart postgresql

Set up databases for catalog and tabular outputs:

    $ sudo -u postgres psql
    postgres=# CREATE DATABASE catalog WITH OWNER postgres;
    CREATE DATABASE
    postgres=# CREATE DATABASE tabular WITH OWNER postgres;
    CREATE DATABASE

Indicate these databases for tiled outputs as demonstrated in the example config file
located at SSRL_Bluesky/BL17_2/tiled/tiled_server_config_postgres_test.yml.

Finally, launch Tiled with the appropriate config file.

    $ tiled serve config tiled_server_config_postgres_test.yml

Bluesky plans with NXWriter and postgres-backed Tiled subscriptions should now work.

For a quick look into a NeXus-formatted output,
use utils.nexus_tools.inspect_nexus_tree:

    $ python
    >>> from SSRL_Bluesky.BL17_2.utils.nexus_tools import inspect_nexus_tree
    >>> inspect_nexus_tree('/path/to/nxwriter.h5')

For many possible operations on a NeXus-formatted file,
see the nexusformat/NeXpy documentation:
https://nexpy.github.io/nexpy/pythonshell.html

A GUI with built-in high-level functions is also available in NeXpy.
Assuming it is installed (pip install nexpy),
it is easily invoked at the command line:

    $ nexpy

This will open a GUI, and the GUI can be used to open, browse, 
and automatically plot the contents of the h5 file.

To inspect the contents of the postgreSQL backend,
one way is to open a web browser and enter the URL at which tiled is running
(often this will be http://localhost:8000).
For a Tiled server running at this URL, a simple file content browser can be found at
http://localhost:8000/ui/browse.

Another way to inspect the postgreSQL content is through psycopg2.
To install psycopg2, first install libpq-dev, then install it with pip:

    $ sudo apt install libpq-dev
    $ pip install psycopg2

Database inspection is implemented in utils/tiled_tools.py (TODO):

    $ python
    >>> from SSRL_Bluesky.BL17_2.utils.tiled_tools import inspect_postgres_tables
    >>> inspect_postgres_tables(dbname='catalog')
    >>> inspect_postgres_tables(dbname='tabular')

Alternatively, the Tiled Python client can be used:

    $ python
    >>> from SSRL_Bluesky.BL17_2.utils.tiled_tools import inspect_tiled_tree
    >>> inspect_tiled_tree(tiled_uri='http://localhost:8000')

For more instructions about using the Python client, see the Tiled documentation:
https://blueskyproject.io/tiled/tutorials/navigation.html
