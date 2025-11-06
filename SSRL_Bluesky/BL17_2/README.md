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
Install apstools: ::

    $ pip install apstools

To set up the PostgreSQL backend for tiled, first install PostgreSQL: ::

    $ sudo apt install postgresql

Start a psql prompt and set up credentials and databases: ::

    $ sudo -u postgres psql template1
    template1=# ALTER USER postgres with encrypted password 'dbpassword';

It is recommended to edit /etc/postgresql/<version>/main/pg_hba.conf
to use scram-sha-256 authentication for the postgres user on template1.
This has been overlooked in testing, to no immediate detriment.
The config line would read something like this: ::

    hostssl template1       postgres        192.168.1.1/24        scram-sha-256

Then, restart postgres service: ::

    $ sudo systemctl restart postgresql

Set up databases for catalog and tabular outputs: ::

    $ sudo -u postgres psql
    postgres=# CREATE DATABASE catalog WITH OWNER postgres;
    CREATE DATABASE
    postgres=# CREATE DATABASE tabular WITH OWNER postgres;
    CREATE DATABASE

Indicate these databases for tiled outputs as demonstrated in the example config file
located at SSRL_Bluesky/BL17_2/tiled/tiled_server_config_postgres_test.yml.

Bluesky plans with NXWriter and postgres-backed Tiled subscriptions should now work.

