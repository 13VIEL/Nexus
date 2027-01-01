/* Example plugin. Build it with nexus_api.h on the include path:
 *     cl /LD /I<folder of nexus_api.h> example.c
 * then put example.dll in the "plugins" folder beside NexusOmega.exe. */
#include "nexus_api.h"
#include <stdio.h>
#include <string.h>

__declspec(dllexport) const char* nexus_plugin_commands(void) { return "Count bytes of this section\nMark this place"; }

static const char* number_after(const char* s, const char* key, unsigned long long* v) {
    s = strstr(s, key);
    return s && sscanf(s + strlen(key), "%llu", v) == 1 ? s : 0;
}

__declspec(dllexport) int nexus_plugin_run(int command, const nexus_host* h) {
    char line[200];
    if (h->version != NEXUS_API_VERSION) return 0;
    if (command == 0) { /* answers are JSON; a real plugin would use a JSON library */
        const char* s = h->query(h->program, "sections", 0, 0, 0);
        unsigned long long at, size;
        while (s && (s = number_after(s, "\"address\":", &at)) != 0 && number_after(s, "\"size\":", &size)) {
            if (h->cursor >= at && h->cursor - at < size) {
                unsigned char b[4096];
                unsigned long long zero = 0, done = 0;
                size_t n;
                while (done < size && (n = h->read(h->program, at + done, b, sizeof b)) != 0) {
                    for (size_t i = 0; i < n; ++i) zero += !b[i];
                    done += n;
                }
                snprintf(line, sizeof line, "%llu bytes read, %llu of them zero", done, zero);
                h->print(h->self, line);
                return 1;
            }
            ++s;
        }
        return 0;
    }
    if (!h->set(h->program, "note", h->cursor, "marked by the example plugin")) return h->print(h->self, h->last_error()), 0;
    h->go(h->self, h->cursor);
    return 1;
}
