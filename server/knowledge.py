"""Knowledge repository and domain expertise analytics."""
from . import db, search
from .services import ApiError
from urllib.parse import urlparse

CATEGORIES = ['Client & Market Intelligence','Domain & Industry Expertise','Technology & Solution Expertise','Project Delivery & Performance Patterns','Quality, Compliance & Security Expertise']
STATUSES = ['Draft','Pending Review','Published','Needs Update','Archived']
TYPES = ['Fixed price','Time & materials','Dedicated team','Internal']
TEMPLATES = {'ADR':'Context\nDecision\nAlternatives\nConsequences', 'SRS/BRD':'Business context\nRequirements\nAcceptance criteria', 'Post-mortem':'Outcome\nWhat worked\nLessons learned\nActions', 'REV–PMO handoff':'Client / ICP\nScope\nConstraints\nHandoff actions'}
EXAMPLE_CONTENT = 'Synthetic example. Replace with approved organizational knowledge.'

def init():
    db.get_conn().executescript('''CREATE TABLE IF NOT EXISTS knowledge_items (
    id INTEGER PRIMARY KEY, title TEXT NOT NULL, summary TEXT NOT NULL, category TEXT NOT NULL,
    industry TEXT NOT NULL, client_icp TEXT NOT NULL DEFAULT '', technology TEXT NOT NULL DEFAULT '',
    project_id INTEGER NOT NULL REFERENCES use_cases(id), project_type TEXT NOT NULL, stage TEXT NOT NULL,
    tags TEXT NOT NULL DEFAULT '', pic_id INTEGER NOT NULL REFERENCES people(id), status TEXT NOT NULL,
    reviewed TEXT NOT NULL DEFAULT '', source_url TEXT NOT NULL DEFAULT '', content TEXT NOT NULL DEFAULT '',
    restricted INTEGER NOT NULL DEFAULT 0, created_by INTEGER NOT NULL REFERENCES users(id),
    updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS knowledge_requests (id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL REFERENCES knowledge_items(id), user_id INTEGER NOT NULL REFERENCES users(id), reason TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', decided_by INTEGER REFERENCES users(id), created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS knowledge_activity (id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL REFERENCES knowledge_items(id), user_id INTEGER NOT NULL REFERENCES users(id), kind TEXT NOT NULL, note TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS knowledge_project ON knowledge_items(project_id);
    ''')
    db.get_conn().commit()

def admin(u): return u['role']=='admin'
def owner(u,r): return admin(u) or u.get('person_id')==r['pic_id']
def editor(u,r): return owner(u,r) or u['id']==r['created_by']
def full(u,r): return not r['restricted'] or owner(u,r) or u['id']==r['created_by'] or bool(db.one("SELECT id FROM knowledge_requests WHERE item_id=? AND user_id=? AND status='approved'",(r['id'],u['id'])))
def visible(u,r): return r['status'] in ('Published','Needs Update') or editor(u,r)
BASE='SELECT k.*, p.full_name AS pic, p.title AS pic_role, uc.title AS project FROM knowledge_items k JOIN people p ON p.id=k.pic_id JOIN use_cases uc ON uc.id=k.project_id'
def safe(u,r):
    r=dict(r); r['can_edit']=editor(u,r); r['can_review']=owner(u,r); r['locked']=not full(u,r)
    if r['locked']: r['content']=''; r['source_url']=''; r['client_icp']=''
    return r

def get(u,i):
    r=db.one(BASE+' WHERE k.id=?',(i,))
    if not r or not visible(u,r): raise ApiError(404,'Knowledge item not found')
    return r

def detail(u, item_id):
    item = safe(u, get(u, item_id))
    item['my_request'] = db.one(
        "SELECT id, status, created FROM knowledge_requests "
        "WHERE item_id=? AND user_id=? ORDER BY id DESC LIMIT 1",
        (item_id, u['id']),
    ) if item['restricted'] else None
    return item

def catalog(u,q):
    result=[]
    for r in db.rows(BASE):
        if not visible(u,r): continue
        r=safe(u,r)
        if any(q.get(f) and str(r[f])!=q[f] for f in ('category','industry','technology','project_type','pic_id','status','project_id')): continue
        hay=search.normalize([r['title'],r['summary'],r['tags']])
        terms=search.expand_query(q.get('q',''))
        if any(not any(search._contains(hay,v) for v in group) for group in terms): continue
        r.pop('content'); r.pop('source_url'); result.append(r)
    result.sort(key=lambda r:(r['updated'],r['id']),reverse=True)
    return result

def meta(u):
    from .services import get_taxonomy
    return {'categories':CATEGORIES,'statuses':STATUSES,'types':TYPES,'templates':TEMPLATES,'taxonomy':get_taxonomy(),'people':db.rows('SELECT id,full_name,title FROM people ORDER BY full_name'),'projects':db.rows('SELECT id,title,industry FROM use_cases ORDER BY title')}

def save(u,b,i=None):
    old=get(u,i) if i else None
    if old and not editor(u,old): raise ApiError(403,'Editing not allowed')
    fields=['title','summary','category','industry','client_icp','technology','project_id','project_type','stage','tags','pic_id','status','reviewed','source_url','content','restricted']
    r={f:b.get(f,old[f] if old else '') for f in fields}
    for f in ('title','summary','stage'):
        if not str(r[f]).strip(): raise ApiError(400,f+' is required')
    from .services import get_taxonomy
    tax=get_taxonomy()
    if r['category'] not in CATEGORIES or r['project_type'] not in TYPES or r['status'] not in STATUSES or r['industry'] not in tax['industry'] or (r['technology'] and r['technology'] not in tax['technology']): raise ApiError(400,'Invalid taxonomy or status')
    try: r['project_id']=int(r['project_id']); r['pic_id']=int(r['pic_id']); r['restricted']=int(r['restricted'] or 0)
    except (ValueError,TypeError): raise ApiError(400,'Invalid project or PIC')
    if r['restricted'] not in (0,1) or not db.one('SELECT id FROM people WHERE id=?',(r['pic_id'],)) or not db.one('SELECT id FROM use_cases WHERE id=?',(r['project_id'],)): raise ApiError(400,'Invalid reference')
    if r['source_url'] and urlparse(r['source_url']).scheme not in ('https','http'): raise ApiError(400,'Source must be an HTTP(S) URL')
    if not admin(u) and (not old or not owner(u,old)):
        if r['status'] not in ('Draft','Pending Review'): raise ApiError(403,'PIC approval required')
    if old and not admin(u) and r['pic_id']!=old['pic_id']: raise ApiError(403,'Only administrator may reassign PIC')
    if old and r['restricted']!=old['restricted'] and not owner(u,old): raise ApiError(403,'Only PIC may change confidentiality')
    vals=tuple(r[f] for f in fields)
    if i: db.execute('UPDATE knowledge_items SET '+','.join(f+'=?' for f in fields)+',updated=CURRENT_TIMESTAMP WHERE id=?',vals+(i,))
    else: i=db.execute('INSERT INTO knowledge_items ('+','.join(fields)+',created_by) VALUES ('+','.join('?' for _ in range(len(fields)+1))+')',vals+(u['id'],))
    return safe(u,get(u,i))

def request(u,i,b):
    r=get(u,i); reason=str(b.get('reason','')).strip()
    if full(u,r) or not reason: raise ApiError(400,'Request not needed or missing reason')
    with db.get_conn() as conn:
        inserted = conn.execute(
            """INSERT INTO knowledge_requests (item_id, user_id, reason)
               SELECT ?, ?, ? WHERE NOT EXISTS (
                   SELECT 1 FROM knowledge_requests
                   WHERE item_id=? AND user_id=? AND status IN ('pending', 'approved')
               )""",
            (i, u['id'], reason, i, u['id']),
        )
        if not inserted.rowcount:
            raise ApiError(400, 'Yêu cầu đã được gửi hoặc đã được duyệt.')
    return {'ok': True}

def requests(u):
    rows = db.rows(
        """SELECT r.*, k.title, k.pic_id, uc.code AS project_code,
                  requester.full_name AS requester, pic.full_name AS approver,
                  decider.full_name AS decider
           FROM knowledge_requests r
           JOIN knowledge_items k ON k.id=r.item_id
           JOIN use_cases uc ON uc.id=k.project_id
           JOIN users requester ON requester.id=r.user_id
           JOIN people pic ON pic.id=k.pic_id
           LEFT JOIN users decider ON decider.id=r.decided_by
           WHERE r.user_id=? OR k.pic_id=? OR ?
           ORDER BY r.id DESC""",
        (u['id'], u.get('person_id'), admin(u)),
    )
    for row in rows:
        row['can_decide'] = row['status'] == 'pending' and owner(u, row)
    return rows

def decide(u,i,b):
    r=db.one('SELECT r.*, k.pic_id FROM knowledge_requests r JOIN knowledge_items k ON k.id=r.item_id WHERE r.id=?',(i,))
    if not r or not owner(u,r): raise ApiError(403,'Approval not allowed')
    s=b.get('status')
    if s not in ('approved', 'rejected'):
        raise ApiError(400, 'Invalid decision')
    with db.get_conn() as conn:
        updated = conn.execute(
            "UPDATE knowledge_requests SET status=?, decided_by=? WHERE id=? AND status='pending'",
            (s, u['id'], i),
        )
        if not updated.rowcount:
            raise ApiError(400, 'Yêu cầu này đã được xử lý.')
    return {'ok': True}

def activity(u,i,b):
    r=get(u,i); kind=b.get('kind'); note=str(b.get('note','')).strip()
    if not full(u,r): raise ApiError(403,'Access required')
    if kind not in ('reuse','feedback') or not note: raise ApiError(400,'Purpose or feedback required')
    db.execute('INSERT INTO knowledge_activity(item_id,user_id,kind,note) VALUES (?,?,?,?)',(i,u['id'],kind,note)); return {'ok':True}

def analytics(u):
    rows=db.rows('''SELECT uc.industry AS domain,p.id,p.full_name,p.title AS role,p.status,COUNT(DISTINCT uc.id) AS projects FROM use_case_pics l JOIN people p ON p.id=l.person_id JOIN use_cases uc ON uc.id=l.use_case_id WHERE uc.industry IS NOT NULL GROUP BY uc.industry,p.id ORDER BY uc.industry,projects DESC,p.full_name''')
    items=catalog(u,{})
    for r in rows: r['published_items']=sum(k['pic_id']==r['id'] and k['industry']==r['domain'] and k['status']=='Published' for k in items)
    rows.sort(key=lambda r:(r['domain'],-r['projects'],-r['published_items'],r['full_name']))
    ids={k['id'] for k in items}; events=[e for e in db.rows('SELECT a.*,k.title FROM knowledge_activity a JOIN knowledge_items k ON k.id=a.item_id ORDER BY a.id DESC') if e['item_id'] in ids]
    return {'ranking':rows,'categories':[{'label':c,'n':sum(k['category']==c for k in items)} for c in CATEGORIES],'statuses':[{'label':s,'n':sum(k['status']==s for k in items)} for s in STATUSES],'reuse':sum(e['kind']=='reuse' for e in events),'feedback':sum(e['kind']=='feedback' for e in events)}

def seed_examples():
    if db.one('SELECT id FROM knowledge_items LIMIT 1'): return
    u=db.one("SELECT * FROM users WHERE role='admin' LIMIT 1")
    projects=db.rows('SELECT uc.*, (SELECT person_id FROM use_case_pics WHERE use_case_id=uc.id LIMIT 1) AS pic FROM use_cases uc WHERE industry IS NOT NULL LIMIT 10')
    for n,p in enumerate(projects):
        if not p['pic']: continue
        c=CATEGORIES[n%5]
        save(u,dict(title=c+' — '+p['title'],summary='Illustrative knowledge overview for '+p['title'],category=c,industry=p['industry'],project_id=p['id'],project_type=TYPES[n%3],stage='Delivery',tags='sample, '+p['industry'],pic_id=p['pic'],status='Published',content=EXAMPLE_CONTENT,restricted=int(n%3==1)))


def seed_access_examples():
    # Additional sample documents give the PM, SA, and Dev each a PIC approval inbox.
    documents = {
        'duc': ('UC-004', CATEGORIES[3], 'Checklist bàn giao hệ thống phòng khám'),
        'khoa': ('UC-005', CATEGORIES[2], 'Kiến trúc tích hợp eKYC'),
        'hung': ('UC-010', CATEGORIES[2], 'Runbook vận hành hệ thống gợi ý sản phẩm'),
    }
    examples = [
        ('UC-002', CATEGORIES[1], None, 'linh', 'minh',
         'Xem tài liệu giải pháp để chuẩn bị proposal cho dự án y tế.'),
        ('UC-005', CATEGORIES[4], None, 'minh', 'linh',
         'Xem checklist bảo mật eKYC để chuẩn bị buổi tư vấn cho khách hàng ngân hàng.'),
        (*documents['khoa'], 'khoa', 'duc',
         'Xem phương án tích hợp để lên kế hoạch bàn giao.'),
        (*documents['hung'], 'hung', 'khoa',
         'Xem hướng dẫn vận hành để rà soát kiến trúc.'),
        (*documents['duc'], 'duc', 'hung',
         'Xem checklist để chuẩn bị hỗ trợ sau bàn giao.'),
        (*documents['duc'], 'duc', 'admin',
         'Xem checklist bàn giao trước khi nhận vai trò Knowledge Manager.'),
    ]
    with db.get_conn() as conn:
        conn.executemany(
            """INSERT INTO knowledge_items
                   (title, summary, category, industry, project_id, project_type, stage,
                    tags, pic_id, status, content, restricted, created_by)
               SELECT :title, 'Tài liệu mẫu cho dự án ' || uc.code, :category, uc.industry, uc.id,
                      'Internal', 'Delivery', 'sample', pic.person_id, 'Published', :content, 1, creator.id
               FROM use_cases uc
               JOIN users creator ON creator.id = uc.created_by AND creator.username = 'admin'
               JOIN users pic ON pic.username = :pic
               WHERE uc.code = :code AND uc.industry IS NOT NULL
                 AND uc.onedrive_url = 'https://onedrive.example.com/sales/Projects/' || uc.code
                 AND EXISTS (
                     SELECT 1 FROM use_case_pics team WHERE team.use_case_id = uc.id AND team.person_id = pic.person_id
                 )
                 AND NOT EXISTS (
                     SELECT 1 FROM knowledge_items k WHERE k.project_id = uc.id AND k.title = :title
                 )""",
            [dict(code=code, pic=pic, title=title, category=category, content=EXAMPLE_CONTENT)
             for pic, (code, category, title) in documents.items()],
        )
        conn.executemany(
            """INSERT INTO knowledge_requests (item_id, user_id, reason, status, decided_by)
               SELECT k.id, requester.id, :reason, :status,
                      CASE WHEN :status = 'approved' THEN pic.id END
               FROM knowledge_items k
               JOIN use_cases uc ON uc.id = k.project_id
               JOIN users creator ON creator.id = k.created_by
               JOIN users pic ON pic.person_id = k.pic_id AND pic.username = :pic
               JOIN users requester ON requester.username = :requester
               WHERE uc.code = :code AND k.status = 'Published' AND k.restricted = 1
                 AND k.title = COALESCE(:title, :category || ' — ' || uc.title) AND k.content = :content
                 AND creator.username = 'admin' AND requester.person_id IS NOT k.pic_id
                 AND (requester.role <> 'admin' OR :status = 'approved')
                 AND NOT EXISTS (
                     SELECT 1 FROM knowledge_requests r
                     WHERE r.item_id = k.id AND r.user_id = requester.id
                 )
               ORDER BY k.id LIMIT 1""",
            [
                dict(code=code, category=category, title=title, pic=pic, requester=requester,
                     reason='Yêu cầu mẫu: ' + reason, content=EXAMPLE_CONTENT,
                     status='approved' if requester == 'admin' else 'pending')
                for code, category, title, pic, requester, reason in examples
            ],
        )
