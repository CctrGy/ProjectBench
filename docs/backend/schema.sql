CREATE TABLE projects (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, root_path TEXT NOT NULL UNIQUE COLLATE NOCASE,
 description TEXT NOT NULL, kind TEXT NOT NULL, status TEXT NOT NULL,
 a INTEGER, b INTEGER, c INTEGER, metadata TEXT NOT NULL CHECK(json_valid(metadata)),
 revision INTEGER NOT NULL DEFAULT 1 CHECK(revision>0), created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 CHECK((a IS NULL AND b IS NULL AND c IS NULL) OR
 (typeof(a)='integer' AND a BETWEEN 0 AND 255 AND typeof(b)='integer' AND b BETWEEN 0 AND 255 AND typeof(c)='integer' AND c BETWEEN 0 AND 255))
) STRICT;
CREATE TABLE parts (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id), parent_id TEXT REFERENCES parts(id),
 name TEXT NOT NULL, relative_path TEXT NOT NULL, kind TEXT NOT NULL, description TEXT NOT NULL,
 a INTEGER, b INTEGER, c INTEGER, metadata TEXT NOT NULL CHECK(json_valid(metadata)),
 revision INTEGER NOT NULL DEFAULT 1 CHECK(revision>0), created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 UNIQUE(project_id,relative_path), UNIQUE(id,project_id),
 FOREIGN KEY(parent_id,project_id) REFERENCES parts(id,project_id), CHECK(parent_id IS NULL OR parent_id!=id),
 CHECK((a IS NULL AND b IS NULL AND c IS NULL) OR
 (typeof(a)='integer' AND a BETWEEN 0 AND 255 AND typeof(b)='integer' AND b BETWEEN 0 AND 255 AND typeof(c)='integer' AND c BETWEEN 0 AND 255))
) STRICT;
CREATE TABLE part_relations (
 source_id TEXT NOT NULL REFERENCES parts(id), target_id TEXT NOT NULL REFERENCES parts(id), kind TEXT NOT NULL,
 PRIMARY KEY(source_id,target_id,kind), CHECK(source_id!=target_id)
) STRICT;
CREATE TRIGGER relations_same_project BEFORE INSERT ON part_relations
 WHEN (SELECT project_id FROM parts WHERE id=NEW.source_id)!=(SELECT project_id FROM parts WHERE id=NEW.target_id)
 BEGIN SELECT RAISE(ABORT,'parts belong to different projects'); END;
CREATE TABLE version_history (
 id TEXT PRIMARY KEY, project_id TEXT REFERENCES projects(id), part_id TEXT REFERENCES parts(id),
 a INTEGER NOT NULL CHECK(a BETWEEN 0 AND 255), b INTEGER NOT NULL CHECK(b BETWEEN 0 AND 255),
 c INTEGER NOT NULL CHECK(c BETWEEN 0 AND 255), created_at TEXT NOT NULL,
 CHECK((project_id IS NOT NULL)+(part_id IS NOT NULL)=1)
) STRICT;
CREATE TABLE variants (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, family TEXT NOT NULL, part_number TEXT NOT NULL,
 manufacturer TEXT NOT NULL, supplier TEXT NOT NULL, lcsc_code TEXT NOT NULL, barcode TEXT NOT NULL,
 category TEXT NOT NULL, subcategory TEXT NOT NULL, package TEXT NOT NULL, description TEXT NOT NULL,
 url_shop TEXT NOT NULL, url_specs TEXT NOT NULL, tags TEXT NOT NULL CHECK(json_valid(tags)),
 "references" TEXT NOT NULL CHECK(json_valid("references")), minimum_stock INTEGER NOT NULL CHECK(minimum_stock>=0),
 purchase_date TEXT, specs TEXT NOT NULL CHECK(json_valid(specs)), metadata TEXT NOT NULL CHECK(json_valid(metadata)),
 archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1)), revision INTEGER NOT NULL DEFAULT 1,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
) STRICT;
CREATE INDEX variants_identity ON variants(part_number,manufacturer);
CREATE INDEX variants_category ON variants(category,subcategory);
CREATE TABLE conditions (
 id TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE, usable INTEGER NOT NULL CHECK(usable IN (0,1))
) STRICT;
INSERT INTO conditions VALUES ('new','Nuevo',1),('used','Usado',1),('worn','Desgastado',1),('broken','Averiado',0);
CREATE TABLE locations (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('warehouse','workbench','project')),
 parent_id TEXT REFERENCES locations(id), project_id TEXT REFERENCES projects(id), part_id TEXT REFERENCES parts(id),
 is_default INTEGER NOT NULL DEFAULT 0 CHECK(is_default IN (0,1)), created_at TEXT NOT NULL,
 CHECK((kind='project' AND project_id IS NOT NULL) OR (kind!='project' AND project_id IS NULL AND part_id IS NULL)),
 CHECK(parent_id IS NULL OR parent_id!=id), FOREIGN KEY(part_id,project_id) REFERENCES parts(id,project_id)
) STRICT;
CREATE UNIQUE INDEX default_project_location ON locations(project_id,coalesce(part_id,'')) WHERE is_default=1;
CREATE TABLE balances (
 variant_id TEXT NOT NULL REFERENCES variants(id), location_id TEXT NOT NULL REFERENCES locations(id),
 condition_id TEXT NOT NULL REFERENCES conditions(id), quantity INTEGER NOT NULL CHECK(quantity>=0),
 verified INTEGER NOT NULL DEFAULT 0 CHECK(verified IN (0,1)), verified_at TEXT,
 PRIMARY KEY(variant_id,location_id,condition_id)
) STRICT;
CREATE TABLE movements (
 id TEXT PRIMARY KEY, variant_id TEXT NOT NULL REFERENCES variants(id), quantity INTEGER NOT NULL CHECK(quantity>0),
 kind TEXT NOT NULL CHECK(kind IN ('entry','transfer','condition','consume','discard','adjustment','reversal')),
 source_location_id TEXT REFERENCES locations(id), source_condition_id TEXT REFERENCES conditions(id),
 destination_location_id TEXT REFERENCES locations(id), destination_condition_id TEXT REFERENCES conditions(id),
 reason TEXT NOT NULL, metadata TEXT NOT NULL CHECK(json_valid(metadata)), created_at TEXT NOT NULL,
 reversed_of TEXT UNIQUE REFERENCES movements(id),
 CHECK((source_location_id IS NULL)=(source_condition_id IS NULL)),
 CHECK((destination_location_id IS NULL)=(destination_condition_id IS NULL)),
 CHECK(source_location_id IS NOT NULL OR destination_location_id IS NOT NULL)
) STRICT;
CREATE INDEX movements_variant ON movements(variant_id,created_at);
CREATE TRIGGER movements_no_update BEFORE UPDATE ON movements BEGIN SELECT RAISE(ABORT,'movements are immutable'); END;
CREATE TRIGGER movements_no_delete BEFORE DELETE ON movements BEGIN SELECT RAISE(ABORT,'movements are immutable'); END;
CREATE TABLE material_needs (
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id), part_id TEXT REFERENCES parts(id),
 variant_id TEXT NOT NULL REFERENCES variants(id), quantity INTEGER NOT NULL CHECK(quantity>0), notes TEXT NOT NULL,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 FOREIGN KEY(part_id,project_id) REFERENCES parts(id,project_id)
) STRICT;
CREATE UNIQUE INDEX needs_scope ON material_needs(project_id,coalesce(part_id,''),variant_id);
CREATE TABLE documents (
 id TEXT PRIMARY KEY, project_id TEXT REFERENCES projects(id), part_id TEXT REFERENCES parts(id),
 variant_id TEXT REFERENCES variants(id), movement_id TEXT REFERENCES movements(id),
 label TEXT NOT NULL, mode TEXT NOT NULL CHECK(mode IN ('link','copy')), source TEXT NOT NULL,
 stored_path TEXT, sha256 TEXT, filename TEXT NOT NULL, created_at TEXT NOT NULL,
 CHECK((project_id IS NOT NULL)+(part_id IS NOT NULL)+(variant_id IS NOT NULL)+(movement_id IS NOT NULL)=1)
) STRICT;
CREATE TABLE events (
 sequence INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT NOT NULL UNIQUE, action TEXT NOT NULL,
 entity_type TEXT NOT NULL, entity_id TEXT NOT NULL, payload TEXT NOT NULL CHECK(json_valid(payload)),
 created_at TEXT NOT NULL, exported INTEGER NOT NULL DEFAULT 0 CHECK(exported IN (0,1))
) STRICT;
CREATE TABLE idempotency (
 key TEXT PRIMARY KEY, payload_hash TEXT NOT NULL, response TEXT NOT NULL CHECK(json_valid(response)), created_at TEXT NOT NULL
) STRICT;
CREATE TABLE settings (key TEXT PRIMARY KEY,value TEXT NOT NULL CHECK(json_valid(value))) STRICT;
