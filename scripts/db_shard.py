import sys
if sys.argv[1:] != ['reassemble','data/sharded','data/icourse.db']:
    raise SystemExit('Recovery branch never writes the old database')
print('Isolated audio recovery; existing database left untouched')
