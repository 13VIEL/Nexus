# Lists the ten largest functions and adds a note to the first one. Run it from the Plugins menu.
import nexus

p = nexus.current()
largest = sorted(p.functions(), key=lambda f: f["size"], reverse=True)[:10]
for f in largest:
    print("%10x  %7d bytes  %3d callers  %s" % (f["address"], f["size"], len(p.callers(f["address"])), f["name"]))
if largest:
    p.note(largest[0]["address"], "largest function")
    nexus.show(largest[0]["address"])
