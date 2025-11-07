import pprint
from collections import OrderedDict

import psycopg2
from tiled import client
from tiled.utils import tree

def inspect_tiled_tree(tiled_uri='http://localhost:8000'):
    tcli = client.from_uri(tiled_uri)
    tree(tcli)

def inspect_postgres_tables(
        dbname='catalog',
        user='postgres',
        password='dbpassword',
        host='localhost'
    ):
    dbconn = psycopg2.connect(
        dbname=dbname,
        user=user,
        password=password,
        host=host
    )
    curs = dbconn.cursor()
    curs.execute("SELECT table_name "\
        "FROM information_schema.tables "\
        "WHERE table_schema = 'public'"
    )
    tbls = curs.fetchall()
    tbl_names = [tbl[0] for tbl in tbls]
    print('database "{}" contains the following tables:'.format(dbname))
    pprint.pprint(tbl_names)
    for tblnm in tbl_names:
        #curs.execute("SELECT * from {} LIMIT 0".format(tblnm))
        #col_names = [desc[0] for desc in curs.description] 
        curs.execute("SELECT column_name, data_type "\
            "FROM information_schema.columns "\
            "WHERE table_name = '{}'".format(tblnm)
        )
        cols = {col[0]:col[1] for col in curs.fetchall()}
        print('table "{}" contains the following columns:'.format(tblnm))
        pprint.pprint(cols)
    for tblnm in tbl_names:
        curs.execute("SELECT * from {}".format(tblnm))
        rows = curs.fetchall() 
        print('table "{}" contains:'.format(tblnm))
        pprint.pprint(rows)
inspect_tiled_tree()
