/* C interface of the NEXUS Omega engine, for plugins and for other languages. python/nexus.py is built on it.
 *
 * Text is UTF-8. Queries answer in JSON; an answer stays valid until the next query on the same object.
 * NULL or 0 means failure, and nx_last_error() says why. Use an object from one thread at a time. */
#ifndef NEXUS_API_H
#define NEXUS_API_H
#include <stddef.h>
#include <stdint.h>
#if defined(NEXUS_API_BUILD)
#define NX_API __declspec(dllexport)
#else
#define NX_API
#endif
#ifdef __cplusplus
extern "C" {
#endif
#define NEXUS_API_VERSION 1

typedef struct nx_program nx_program;
typedef struct nx_debugger nx_debugger;

NX_API int nx_api_version(void);
NX_API const char* nx_last_error(void); /* of the calling thread */

NX_API nx_program* nx_open(const char* path); /* a binary or a saved project (.nxo); nothing in it is run */
NX_API void nx_close(nx_program*);

/* what:  info  functions  symbols  imports  sections  strings  classes  log
 *        function(a)  instructions(a)  decompile(a)  ir(a)  trace(a)  callers(a)  callees(a)   a: any address in the function
 *        disassemble(a, b = how many)  xrefs(a)  name(a)  find(text) */
NX_API const char* nx_query(nx_program*, const char* what, uint64_t a, uint64_t b, const char* text);
NX_API size_t nx_read(nx_program*, uint64_t address, void* out, size_t size); /* bytes of the file, returns how many */
NX_API int nx_set(nx_program*, const char* what, uint64_t address, const char* text); /* what: name, note. Empty text removes it */
NX_API int nx_save(nx_program*, const char* path); /* as a project */

/* Debugging runs the real program. 64-bit Windows programs only. Free the debugger before its program.
 * command: start(text = arguments)  start_dll(text = "host path\narguments")  attach(a = process id)  detach  stop
 *          continue  into  over  out  pause                        these return at once: then call nx_debug_wait
 *          breakpoint(a = address in the file, toggles)  condition(a, text)
 *          watch(a = address, b = slot | kind << 8 | size << 16 | loaded << 24; kind 0 none 1 execute 2 write 3 access)
 *          register(a = index as in the state, b = value)  thread(a = id)  write(a = loaded address, text = hex bytes)
 *          memory(a = loaded address to include in the state) */
NX_API nx_debugger* nx_debug_new(nx_program*);
NX_API void nx_debug_free(nx_debugger*);
NX_API int nx_debug(nx_debugger*, const char* command, uint64_t a, uint64_t b, const char* text);
/* Waits until the program pauses or ends, at most ms milliseconds, and returns the state. */
NX_API const char* nx_debug_wait(nx_debugger*, uint32_t ms);

/* --- plugins: a DLL in the "plugins" folder beside the program, with these two exports ---
 *   const char* nexus_plugin_commands(void);                         one command per line
 *   int nexus_plugin_run(int command, const nexus_host* host);       0-based; 0 means it failed */
typedef struct nexus_host {
    uint32_t size, version; /* of this structure, NEXUS_API_VERSION */
    nx_program* program;    /* the open program */
    uint64_t cursor;        /* selected address */
    const char* (*query)(nx_program*, const char* what, uint64_t a, uint64_t b, const char* text);
    size_t (*read)(nx_program*, uint64_t address, void* out, size_t size);
    int (*set)(nx_program*, const char* what, uint64_t address, const char* text);
    const char* (*last_error)(void);
    void (*print)(void* self, const char* text); /* to the console */
    void (*go)(void* self, uint64_t address);    /* show this address when the command ends */
    void* self;
} nexus_host;
#ifdef __cplusplus
}
#endif
#endif
