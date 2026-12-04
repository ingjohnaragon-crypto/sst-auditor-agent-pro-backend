#!/bin/sh
# .openspec-cli/lib/jira.sh
# Jira Cloud REST API v3 helpers.
# Requires: curl, py/python3

# Prefer Windows curl.exe in Git Bash — the MSYS curl often hangs on DNS.
# Always use connect/max timeouts so os-* fails fast instead of freezing.
os_curl() {
  _curl_bin="curl"
  if command -v curl.exe > /dev/null 2>&1; then
    _curl_bin="curl.exe"
  fi
  "$_curl_bin" -sS --connect-timeout 15 --max-time 60 "$@"
}

# ── Fetch a Jira ticket ──────────────────────────────────────
os_jira_fetch_ticket() {
  ticket_id="$1"
  os_step "Fetching ticket $ticket_id from Jira..."

  response=$(os_curl \
    -u "$JIRA_EMAIL:$JIRA_TOKEN" \
    -H "Accept: application/json" \
    "$JIRA_BASE_URL/rest/api/3/issue/$ticket_id") || {
    os_error "No se pudo contactar Jira (timeout/DNS). Reintenta o usa PowerShell."
    os_info  "Host: $JIRA_BASE_URL"
    exit 1
  }

  if [ -z "$response" ]; then
    os_error "Respuesta vacía de Jira al pedir $ticket_id (red/DNS)."
    exit 1
  fi

  if echo "$response" | grep -q "errorMessages"; then
    msg=$(echo "$response" | py -c \
      "import sys,json; d=json.load(sys.stdin); print(d['errorMessages'][0])" \
      2>/dev/null || echo "$response")
    os_error "Jira error: $msg"
    exit 1
  fi

  JIRA_TICKET_ID="$ticket_id"

  JIRA_SUMMARY=$(echo "$response" | py -c \
    "import sys,json; d=json.load(sys.stdin); print(d['fields']['summary'])" \
    2>/dev/null || echo "")

  JIRA_STATUS=$(echo "$response" | py -c \
    "import sys,json; d=json.load(sys.stdin); print(d['fields']['status']['name'])" \
    2>/dev/null || echo "")

  JIRA_TYPE=$(echo "$response" | py -c \
    "import sys,json; d=json.load(sys.stdin); print(d['fields']['issuetype']['name'])" \
    2>/dev/null || echo "")

  JIRA_ASSIGNEE=$(echo "$response" | py -c \
    "import sys,json; d=json.load(sys.stdin); a=d['fields'].get('assignee') or {}; print(a.get('displayName','Unassigned'))" \
    2>/dev/null || echo "Unassigned")

  JIRA_DESCRIPTION=$(echo "$response" | py -c \
"import sys,json
d=json.load(sys.stdin)
raw=d['fields'].get('description') or {}
def adf(n):
  if not n: return ''
  t=n.get('type','')
  if t=='text': return n.get('text','')
  if t=='hardBreak': return '\n'
  return ''.join(adf(c) for c in n.get('content',[]))+(('\n') if t in ('paragraph','heading','listItem','bulletList','orderedList') else '')
print(adf(raw).strip() or 'No description provided.')
" 2>/dev/null || echo "No description provided.")

  export JIRA_TICKET_ID JIRA_SUMMARY JIRA_STATUS JIRA_TYPE \
         JIRA_ASSIGNEE JIRA_DESCRIPTION

  os_success "Ticket: [$JIRA_STATUS] $JIRA_SUMMARY"
}

# ── Fetch subtasks of a ticket (the HU) ──────────────────────
os_jira_fetch_subtasks() {
  ticket_id="$1"
  os_step "Fetching subtasks for $ticket_id..."

  response=$(os_curl \
    -u "$JIRA_EMAIL:$JIRA_TOKEN" \
    -H "Accept: application/json" \
    -G \
    --data-urlencode "jql=parent=$ticket_id ORDER BY created ASC" \
    --data-urlencode "fields=summary,status,issuetype,description,assignee" \
    --data-urlencode "maxResults=50" \
    "$JIRA_BASE_URL/rest/api/3/search/jql") || {
    os_warn "No se pudieron cargar subtareas (timeout/DNS)."
    JIRA_SUBTASK_KEYS=""
    JIRA_SUBTASKS_CONTEXT="No subtasks found for this ticket."
    export JIRA_SUBTASK_KEYS JIRA_SUBTASKS_CONTEXT
    return 0
  }

  JIRA_SUBTASK_KEYS=$(echo "$response" | py -c \
    "import sys,json; d=json.load(sys.stdin); print(' '.join(i['key'] for i in d.get('issues',[])))" \
    2>/dev/null || echo "")

  JIRA_SUBTASKS_CONTEXT=$(echo "$response" | py -c \
"import sys,json
def adf(n):
  if not n: return ''
  t=n.get('type','')
  if t=='text': return n.get('text','')
  if t=='hardBreak': return '\n'
  return ''.join(adf(c) for c in n.get('content',[]))+(('\n') if t in ('paragraph','heading','listItem','bulletList','orderedList') else '')
d=json.load(sys.stdin)
blocks=[]
for i in d.get('issues',[]):
  f=i['fields']
  desc=adf(f.get('description') or {}).strip() or 'No description provided.'
  blocks.append('### '+i['key']+' - '+f['summary']+'\nStatus: '+f['status']['name']+'\n\n'+desc)
print('\n\n---\n\n'.join(blocks) if blocks else 'No subtasks found for this ticket.')
" 2>/dev/null || echo "No subtasks found for this ticket.")

  export JIRA_SUBTASK_KEYS JIRA_SUBTASKS_CONTEXT

  count=0
  for _k in $JIRA_SUBTASK_KEYS; do count=$((count + 1)); done
  os_success "Found $count subtask(s)"
}

# ── Print subtasks summary ───────────────────────────────────
os_jira_print_subtasks() {
  if [ -z "$JIRA_SUBTASK_KEYS" ]; then
    os_info "Subtasks : none"
    return
  fi
  os_divider
  os_label "  Subtasks:"
  for _k in $JIRA_SUBTASK_KEYS; do
    os_info "  - $_k"
  done
  os_divider
}

# ── Print ticket summary ─────────────────────────────────────
os_jira_print_ticket() {
  os_divider
  os_label "  Jira Ticket: $JIRA_TICKET_ID"
  os_divider
  os_info "Summary  : $JIRA_SUMMARY"
  os_info "Type     : $JIRA_TYPE"
  os_info "Status   : $JIRA_STATUS"
  os_info "Assignee : $JIRA_ASSIGNEE"
  os_divider
  if [ -n "$JIRA_DESCRIPTION" ] && [ "$JIRA_DESCRIPTION" != "No description provided." ]; then
    os_label "  Description:"
    echo "$JIRA_DESCRIPTION" | head -10
    os_divider
  fi
}

# ── Get valid transitions ────────────────────────────────────
os_jira_get_transitions() {
  ticket_id="$1"
  os_curl \
    -u "$JIRA_EMAIL:$JIRA_TOKEN" \
    -H "Accept: application/json" \
    "$JIRA_BASE_URL/rest/api/3/issue/$ticket_id/transitions" \
  | py -c \
    "import sys,json; [print(t['id']+'|'+t['name']) for t in json.load(sys.stdin).get('transitions',[])]" \
    2>/dev/null
}

# ── Transition ticket to new status ─────────────────────────
os_jira_transition() {
  ticket_id="$1"
  transition_name="$2"

  os_step "Fetching transitions for $ticket_id..."
  transitions=$(os_jira_get_transitions "$ticket_id")

  transition_id=$(echo "$transitions" | grep -i "$transition_name" | head -1 | cut -d'|' -f1)

  if [ -z "$transition_id" ]; then
    os_warn "Transition '$transition_name' not found. Available transitions:"
    echo "$transitions" | sed 's/|/ -> /' | sed 's/^/  /'
    return 1
  fi

  result=$(os_curl -o /dev/null -w "%{http_code}" \
    -X POST \
    -u "$JIRA_EMAIL:$JIRA_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{\"transition\":{\"id\":\"$transition_id\"}}" \
    "$JIRA_BASE_URL/rest/api/3/issue/$ticket_id/transitions")

  if [ "$result" = "204" ]; then
    os_success "Ticket $ticket_id moved to: $transition_name"
    return 0
  else
    os_warn "Could not transition ticket (HTTP $result)"
    return 1
  fi
}

# ── Done status helpers (Listo / categoría done) ─────────────
os_jira_status_is_done() {
  _status_name="$1"
  _status_cat="${2:-}"
  case "$_status_cat" in
    done|DONE) return 0 ;;
  esac
  echo "$_status_name" | grep -qiE '^(listo|done|finalizad[ao]|cerrad[ao]|completad[ao])$'
}

# Fetch parent key + whether issue is a subtask. Sets:
#   JIRA_PARENT_KEY, JIRA_IS_SUBTASK (true/false)
os_jira_fetch_hierarchy() {
  _ticket="$1"
  _json=$(os_curl \
    -u "$JIRA_EMAIL:$JIRA_TOKEN" \
    -H "Accept: application/json" \
    "$JIRA_BASE_URL/rest/api/3/issue/$_ticket?fields=parent,issuetype,status" 2>/dev/null) || {
    JIRA_PARENT_KEY=""
    JIRA_IS_SUBTASK="false"
    export JIRA_PARENT_KEY JIRA_IS_SUBTASK
    return 1
  }

  JIRA_PARENT_KEY=$(echo "$_json" | py -c "
import sys, json
f = (json.load(sys.stdin).get('fields') or {})
print((f.get('parent') or {}).get('key') or '')
" 2>/dev/null || echo "")

  JIRA_IS_SUBTASK=$(echo "$_json" | py -c "
import sys, json
f = (json.load(sys.stdin).get('fields') or {})
itype = f.get('issuetype') or {}
parent = f.get('parent') or {}
print('true' if (itype.get('subtask') or parent.get('key')) else 'false')
" 2>/dev/null || echo "false")

  export JIRA_PARENT_KEY JIRA_IS_SUBTASK
}

# Lists child issues that are NOT done. Sets JIRA_PENDING_SUBTASKS (space-separated).
os_jira_list_pending_subtasks() {
  _parent="$1"
  _resp=$(os_curl \
    -u "$JIRA_EMAIL:$JIRA_TOKEN" \
    -H "Accept: application/json" \
    -G \
    --data-urlencode "jql=parent=$_parent ORDER BY created ASC" \
    --data-urlencode "fields=summary,status" \
    --data-urlencode "maxResults=50" \
    "$JIRA_BASE_URL/rest/api/3/search/jql" 2>/dev/null) || {
    JIRA_PENDING_SUBTASKS=""
    export JIRA_PENDING_SUBTASKS
    return 1
  }

  JIRA_PENDING_SUBTASKS=$(echo "$_resp" | py -c "
import sys, json, re
DONE = re.compile(r'^(listo|done|finalizad[ao]|cerrad[ao]|completad[ao])$', re.I)
d = json.load(sys.stdin)
pending = []
for i in d.get('issues', []):
    st = (i.get('fields') or {}).get('status') or {}
    name = st.get('name') or ''
    cat = ((st.get('statusCategory') or {}).get('key') or '').lower()
    if cat == 'done' or DONE.match(name):
        continue
    pending.append(i.get('key') + '[' + name + ']')
print(' '.join(pending))
" 2>/dev/null || echo "")

  export JIRA_PENDING_SUBTASKS
}

# Extract subtask keys from plan "Mapeo de subtareas" (or whole plan as fallback).
# Excludes the parent ticket. Sets JIRA_PLAN_SUBTASKS (space-separated).
os_jira_extract_plan_subtasks() {
  _plan="$1"
  _parent="$2"
  JIRA_PLAN_SUBTASKS=""
  if [ ! -f "$_plan" ]; then
    export JIRA_PLAN_SUBTASKS
    return 0
  fi

  JIRA_PLAN_SUBTASKS=$(py -X utf8 -c "
import re, sys
path, parent = sys.argv[1], sys.argv[2]
text = open(path, encoding='utf-8').read()
# Prefer section Mapeo de subtareas / Subtask Mapping until next ## heading
m = re.search(
    r'(?is)###?\s*(Mapeo de subtareas|Subtask Mapping)\s*\n(.*?)(?=\n##\s|\Z)',
    text,
)
chunk = m.group(2) if m else text
if m:
    low = m.group(2).lower()
    if ('no hay subtareas' in low or 'no subtasks' in low) and not re.search(r'\b[A-Z][A-Z0-9]+-\d+\b', m.group(2)):
        print('')
        raise SystemExit(0)
SKIP = re.compile(
    r'(fuera de este|fuera de alcance|out of scope|plan aparte|otro repo|frontend only|backend only)',
    re.I,
)
keys = []
seen = set()
for line in chunk.splitlines():
    if SKIP.search(line):
        continue
    for k in re.findall(r'\b([A-Z][A-Z0-9]+-\d+)\b', line):
        if k == parent or k in seen:
            continue
        seen.add(k)
        keys.append(k)
print(' '.join(keys))
" "$_plan" "$_parent" 2>/dev/null || echo "")

  export JIRA_PLAN_SUBTASKS
}

# Resolve subtasks in scope for this work unit:
# 1) keys from plan mapeo if present
# 2) else live Jira children of the ticket
# Sets JIRA_WORK_SUBTASKS
os_jira_resolve_work_subtasks() {
  _ticket="$1"
  _plan="${2:-}"
  JIRA_WORK_SUBTASKS=""

  if [ -n "$_plan" ] && [ -f "$_plan" ]; then
    os_jira_extract_plan_subtasks "$_plan" "$_ticket"
    if [ -n "$JIRA_PLAN_SUBTASKS" ]; then
      JIRA_WORK_SUBTASKS="$JIRA_PLAN_SUBTASKS"
      export JIRA_WORK_SUBTASKS
      return 0
    fi
  fi

  _resp=$(os_curl \
    -u "$JIRA_EMAIL:$JIRA_TOKEN" \
    -H "Accept: application/json" \
    -G \
    --data-urlencode "jql=parent=$_ticket ORDER BY created ASC" \
    --data-urlencode "fields=key" \
    --data-urlencode "maxResults=50" \
    "$JIRA_BASE_URL/rest/api/3/search/jql" 2>/dev/null) || {
    export JIRA_WORK_SUBTASKS
    return 0
  }

  JIRA_WORK_SUBTASKS=$(echo "$_resp" | py -c "
import sys, json
d = json.load(sys.stdin)
print(' '.join(i.get('key','') for i in d.get('issues',[]) if i.get('key')))
" 2>/dev/null || echo "")

  export JIRA_WORK_SUBTASKS
}

# Transition ticket + related work subtasks (e.g. En revisión on parent PR).
os_jira_transition_work_scope() {
  _ticket="$1"
  _status="$2"
  _plan="${3:-}"

  os_jira_transition "$_ticket" "$_status" || true
  os_jira_resolve_work_subtasks "$_ticket" "$_plan"
  if [ -z "$JIRA_WORK_SUBTASKS" ]; then
    return 0
  fi
  os_info "También $_status en subtareas del plan/HU:"
  for _sub in $JIRA_WORK_SUBTASKS; do
    os_info "  → $_sub"
    os_jira_transition "$_sub" "$_status" || true
  done
}

# APPROVE tree: Listo cada subtarea del alcance y luego la HU (si aplica).
os_jira_approve_work_scope() {
  _ticket="$1"
  _plan="${2:-}"

  os_jira_fetch_hierarchy "$_ticket" || true
  os_jira_resolve_work_subtasks "$_ticket" "$_plan"

  if [ -n "$JIRA_WORK_SUBTASKS" ] && [ "$JIRA_IS_SUBTASK" != "true" ]; then
    os_step "Cerrando subtareas del alcance antes de la HU $_ticket..."
    for _sub in $JIRA_WORK_SUBTASKS; do
      os_jira_mark_listo "$_sub" || true
    done
    # Si alguna subtarea fuera del alcance sigue pendiente, no forzar la HU.
    os_jira_mark_listo "$_ticket" || true
    return 0
  fi

  os_jira_mark_listo "$_ticket" || true
}

# Mark ticket Listo with HU/subtask rules:
# - Historia con subtareas: solo Listo si TODAS las subtareas están Listo/done.
# - Subtarea: marca Listo; si el resto de hermanas están Listo, cierra la HU padre.
os_jira_mark_listo() {
  _ticket="$1"
  os_step "Evaluando cierre Listo para $_ticket (HU/subtareas)..."

  os_jira_fetch_hierarchy "$_ticket" || true

  if [ "$JIRA_IS_SUBTASK" != "true" ]; then
    os_jira_list_pending_subtasks "$_ticket" || true
    if [ -n "$JIRA_PENDING_SUBTASKS" ]; then
      os_warn "No se marca $_ticket como Listo: hay subtareas pendientes."
      for _p in $JIRA_PENDING_SUBTASKS; do
        os_info "  - $_p"
      done
      os_info "Completa las subtareas antes de cerrar la historia."
      return 1
    fi
    os_jira_transition "$_ticket" "Listo"
    return $?
  fi

  # Subtarea: cerrar esta, y la padre solo si no quedan hermanas pendientes.
  if ! os_jira_transition "$_ticket" "Listo"; then
    return 1
  fi

  _parent="$JIRA_PARENT_KEY"
  if [ -z "$_parent" ]; then
    return 0
  fi

  os_jira_list_pending_subtasks "$_parent" || true
  if [ -n "$JIRA_PENDING_SUBTASKS" ]; then
    os_info "HU $_parent aún tiene subtareas pendientes (no se cierra):"
    for _p in $JIRA_PENDING_SUBTASKS; do
      os_info "  - $_p"
    done
    return 0
  fi

  os_step "Todas las subtareas de $_parent están Listo — cerrando historia..."
  os_jira_transition "$_parent" "Listo" || true
  return 0
}


# ── Create a Jira ticket ─────────────────────────────────────
# Usage: os_jira_create_ticket <project_key> <summary> <type> <description>
os_jira_create_ticket() {
  _project="$1"
  _summary="$2"
  _type="${3:-Story}"
  _desc="$4"

  os_step "Creating $_type in project $_project..."

  _payload=$(py -c "
import json, sys

summary     = sys.argv[1]
description = sys.argv[2]
project     = sys.argv[3]
issuetype   = sys.argv[4]

paragraphs = []
for para in description.split('\n\n'):
    para = para.strip()
    if para:
        paragraphs.append({
            'type': 'paragraph',
            'content': [{'type': 'text', 'text': para}]
        })

body = {
    'fields': {
        'project':     {'key': project},
        'summary':     summary,
        'issuetype':   {'name': issuetype},
        'description': {
            'type':    'doc',
            'version': 1,
            'content': paragraphs or [
                {'type': 'paragraph',
                 'content': [{'type': 'text', 'text': description}]}
            ]
        }
    }
}
print(json.dumps(body))
" "$_summary" "$_desc" "$_project" "$_type")

  _response=$(os_curl \
    -X POST \
    -u "$JIRA_EMAIL:$JIRA_TOKEN" \
    -H "Accept: application/json" \
    -H "Content-Type: application/json" \
    -d "$_payload" \
    "$JIRA_BASE_URL/rest/api/3/issue")

  if echo "$_response" | grep -q '"id"'; then
    CREATED_TICKET_KEY=$(echo "$_response" | py -c \
      "import sys,json; print(json.load(sys.stdin)['key'])" 2>/dev/null)
    CREATED_TICKET_URL="$JIRA_BASE_URL/browse/$CREATED_TICKET_KEY"
    export CREATED_TICKET_KEY CREATED_TICKET_URL
    os_success "Created: $CREATED_TICKET_KEY"
    os_info "URL: $CREATED_TICKET_URL"
  else
    _err=$(echo "$_response" | py -c \
      "import sys,json; d=json.load(sys.stdin); print(d.get('errorMessages',['Unknown'])[0])" \
      2>/dev/null || echo "$_response")
    os_error "Could not create ticket: $_err"
    return 1
  fi
}

# ── List tickets in a project ────────────────────────────────
# Usage: os_jira_list_tickets <project_key> [status]
os_jira_list_tickets() {
  _project="$1"
  _status="${2:-}"

  if [ -n "$_status" ]; then
    _jql="project=$_project AND status=\"$_status\" ORDER BY created DESC"
  else
    _jql="project=$_project ORDER BY created DESC"
  fi

  os_curl \
    -u "$JIRA_EMAIL:$JIRA_TOKEN" \
    -H "Accept: application/json" \
    -G \
    --data-urlencode "jql=$_jql" \
    --data-urlencode "fields=summary,status,issuetype,assignee" \
    --data-urlencode "maxResults=20" \
    "$JIRA_BASE_URL/rest/api/3/search/jql" \
  | py -c "
import sys, json
data   = json.load(sys.stdin)
issues = data.get('issues', [])
if not issues:
    print('  No tickets found.')
else:
    for issue in issues:
        f      = issue['fields']
        key    = issue['key']
        summ   = f['summary'][:55]
        status = f['status']['name']
        itype  = f['issuetype']['name']
        print(f'  {key:<12} [{status:<16}] {itype:<12} {summ}')
" 2>/dev/null
}

