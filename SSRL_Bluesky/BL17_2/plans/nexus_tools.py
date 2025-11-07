from nexusformat.nexus import nxload

def inspect_nexus_tree(filepath):
    root = nxload(filepath)
    print(root.tree)
