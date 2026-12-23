"""Where pr.py finds what it runs with. pr.py checks an item on the Cinch VMs through
the private runner's scripts (hosts, sandbox, stage3) and takes their settings from the private runner's
conf.py, which also holds the commits' authorship and trailer (its PR) and the fork's
push-only copy; this file names only that checkout."""

# The the private runner checkout, relative to the directory holding this one, so the main checkouts
# under a maintainer's checkout and a workspace's under a workspace resolve alike.
INFRA = '../the private runner'
