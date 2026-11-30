-- Kazakh category names for Family Budget Tracker (Team 38).
-- Safe: UPDATE only, no row is deleted; transactions keep category_id.
-- A row is skipped when the family already has a category with the new name,
-- because categories are UNIQUE by (family_id, name, kind).
-- Run:  psql "$DATABASE_URL" -f sql/category_names_kk.sql

BEGIN;

UPDATE categories c SET name = 'Азық-түлік'
 WHERE c.name = 'Food'
   AND NOT EXISTS (SELECT 1 FROM categories x
                    WHERE x.family_id = c.family_id AND x.kind = c.kind
                      AND x.name = 'Азық-түлік');

UPDATE categories c SET name = 'Тұрғын үй және коммуналдық қызметтер'
 WHERE c.name = 'Housing & utilities'
   AND NOT EXISTS (SELECT 1 FROM categories x
                    WHERE x.family_id = c.family_id AND x.kind = c.kind
                      AND x.name = 'Тұрғын үй және коммуналдық қызметтер');

UPDATE categories c SET name = 'Білім'
 WHERE c.name = 'Education'
   AND NOT EXISTS (SELECT 1 FROM categories x
                    WHERE x.family_id = c.family_id AND x.kind = c.kind
                      AND x.name = 'Білім');

UPDATE categories c SET name = 'Сатып алу'
 WHERE c.name = 'Shopping'
   AND NOT EXISTS (SELECT 1 FROM categories x
                    WHERE x.family_id = c.family_id AND x.kind = c.kind
                      AND x.name = 'Сатып алу');

UPDATE categories c SET name = 'Ойын-сауық'
 WHERE c.name = 'Entertainment'
   AND NOT EXISTS (SELECT 1 FROM categories x
                    WHERE x.family_id = c.family_id AND x.kind = c.kind
                      AND x.name = 'Ойын-сауық');

UPDATE categories c SET name = 'Көлік'
 WHERE c.name = 'Transport'
   AND NOT EXISTS (SELECT 1 FROM categories x
                    WHERE x.family_id = c.family_id AND x.kind = c.kind
                      AND x.name = 'Көлік');

UPDATE categories c SET name = 'Денсаулық'
 WHERE c.name = 'Health'
   AND NOT EXISTS (SELECT 1 FROM categories x
                    WHERE x.family_id = c.family_id AND x.kind = c.kind
                      AND x.name = 'Денсаулық');

UPDATE categories c SET name = 'Басқа'
 WHERE c.name = 'Other'
   AND c.kind = 'expense'
   AND NOT EXISTS (SELECT 1 FROM categories x
                    WHERE x.family_id = c.family_id AND x.kind = c.kind
                      AND x.name = 'Басқа');

UPDATE categories c SET name = 'Жалақы'
 WHERE c.name = 'Salary'
   AND NOT EXISTS (SELECT 1 FROM categories x
                    WHERE x.family_id = c.family_id AND x.kind = c.kind
                      AND x.name = 'Жалақы');

UPDATE categories c SET name = 'Фриланс'
 WHERE c.name = 'Freelance'
   AND NOT EXISTS (SELECT 1 FROM categories x
                    WHERE x.family_id = c.family_id AND x.kind = c.kind
                      AND x.name = 'Фриланс');

UPDATE categories c SET name = 'Сыйлық'
 WHERE c.name = 'Gift'
   AND NOT EXISTS (SELECT 1 FROM categories x
                    WHERE x.family_id = c.family_id AND x.kind = c.kind
                      AND x.name = 'Сыйлық');

UPDATE categories c SET name = 'Басқа кіріс'
 WHERE c.name = 'Other income'
   AND NOT EXISTS (SELECT 1 FROM categories x
                    WHERE x.family_id = c.family_id AND x.kind = c.kind
                      AND x.name = 'Басқа кіріс');

-- Control: the number of transactions must not change.
SELECT COUNT(*) AS transactions_total FROM transactions;

COMMIT;

-- Rollback (run the block you applied):
-- UPDATE categories SET name = 'Food' WHERE name = 'Азық-түлік';
-- UPDATE categories SET name = 'Housing & utilities' WHERE name = 'Тұрғын үй және коммуналдық қызметтер';
-- UPDATE categories SET name = 'Education' WHERE name = 'Білім';
-- UPDATE categories SET name = 'Shopping' WHERE name = 'Сатып алу';
-- UPDATE categories SET name = 'Entertainment' WHERE name = 'Ойын-сауық';
-- UPDATE categories SET name = 'Transport' WHERE name = 'Көлік';
-- UPDATE categories SET name = 'Health' WHERE name = 'Денсаулық';
-- UPDATE categories SET name = 'Other' WHERE name = 'Басқа' AND kind = 'expense';
-- UPDATE categories SET name = 'Salary' WHERE name = 'Жалақы';
-- UPDATE categories SET name = 'Freelance' WHERE name = 'Фриланс';
-- UPDATE categories SET name = 'Gift' WHERE name = 'Сыйлық';
-- UPDATE categories SET name = 'Other income' WHERE name = 'Басқа кіріс';
