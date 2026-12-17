-- Run once in Supabase: SQL Editor -> New query -> Run
begin;

create table public.employees (
  id uuid primary key default gen_random_uuid(),
  auth_user_id uuid unique references auth.users (id) on delete set null,
  employee_number text not null unique,
  full_name text not null,
  department text not null,
  job_title text,
  email text unique,
  phone text,
  role text not null default 'employee' check (role in ('employee', 'technician', 'manager')),
  is_active boolean not null default true,
  created_at timestamptz not null default now()
);

create table public.fault_categories (
  id smallint generated always as identity primary key,
  code text not null unique,
  name_he text not null,
  default_priority text not null default 'medium' check (default_priority in ('low', 'medium', 'high', 'urgent')),
  sla_hours int not null check (sla_hours > 0),
  is_active boolean not null default true
);

create table public.inventory_items (
  id uuid primary key default gen_random_uuid(),
  sku text not null unique,
  name_he text not null,
  category_id smallint not null references public.fault_categories (id),
  item_type text not null check (item_type in ('equipment', 'spare_part', 'supply')),
  quantity int not null default 0 check (quantity >= 0),
  min_quantity int not null default 0 check (min_quantity >= 0),
  location text,
  is_active boolean not null default true,
  updated_at timestamptz not null default now()
);

create table public.tickets (
  id bigint generated always as identity primary key,
  idempotency_key text unique,
  reporter_id uuid not null references public.employees (id),
  category_id smallint not null references public.fault_categories (id),
  title text not null check (char_length(title) between 3 and 120),
  description text not null check (char_length(description) between 5 and 1000),
  location text not null,
  priority text not null default 'medium' check (priority in ('low', 'medium', 'high', 'urgent')),
  status text not null default 'new' check (status in
    ('new', 'pending_approval', 'approved', 'rejected', 'in_progress', 'waiting_for_parts', 'resolved', 'closed')),
  assigned_to uuid references public.employees (id),
  approved_by uuid references public.employees (id),
  approved_at timestamptz,
  resolved_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.ticket_items (
  ticket_id bigint not null references public.tickets (id) on delete cascade,
  item_id uuid not null references public.inventory_items (id),
  quantity int not null check (quantity > 0),
  primary key (ticket_id, item_id)
);

create index on public.tickets (status);
create index on public.tickets (reporter_id);
create index on public.tickets (assigned_to);
create index on public.inventory_items (category_id);

create function public.set_updated_at() returns trigger
language plpgsql set search_path = '' as $$
begin
  new.updated_at = now();
  return new;
end $$;

create trigger tickets_updated_at before update on public.tickets
  for each row execute function public.set_updated_at();
create trigger inventory_updated_at before update on public.inventory_items
  for each row execute function public.set_updated_at();

-- Closed system: RLS on, no policies. The publishable key can read nothing;
-- only the server (secret key -> service_role) has access.
alter table public.employees enable row level security;
alter table public.fault_categories enable row level security;
alter table public.inventory_items enable row level security;
alter table public.tickets enable row level security;
alter table public.ticket_items enable row level security;

revoke all on public.employees, public.fault_categories, public.inventory_items,
  public.tickets, public.ticket_items from anon, authenticated;
grant select, insert, update, delete on public.employees, public.fault_categories,
  public.inventory_items, public.tickets, public.ticket_items to service_role;

insert into public.fault_categories (code, name_he, default_priority, sla_hours) values
  ('computers', 'מחשבים וציוד היקפי', 'medium', 24),
  ('network', 'רשת ותקשורת', 'high', 8),
  ('access', 'בקרת כניסה ונוכחות', 'high', 4),
  ('machinery', 'מכונות וקווי ייצור', 'urgent', 2),
  ('electricity', 'חשמל ותאורה', 'high', 4),
  ('facilities', 'מבנה, מיזוג ואינסטלציה', 'medium', 48),
  ('safety', 'בטיחות', 'urgent', 1),
  ('supplies', 'אספקה וציוד לעובדים', 'low', 72);

insert into public.inventory_items (sku, name_he, category_id, item_type, quantity, min_quantity, location)
select v.sku, v.name_he, c.id, v.item_type, v.quantity, v.min_quantity, v.location
from (values
  ('MON-24', 'מסך מחשב 24 אינץ''', 'computers', 'equipment', 12, 3, 'מחסן IT'),
  ('PC-DESK', 'מחשב נייח', 'computers', 'equipment', 5, 2, 'מחסן IT'),
  ('LAPTOP-14', 'מחשב נייד 14 אינץ''', 'computers', 'equipment', 4, 2, 'מחסן IT'),
  ('KB-USB', 'מקלדת USB', 'computers', 'equipment', 20, 5, 'מחסן IT'),
  ('MOUSE-USB', 'עכבר USB', 'computers', 'equipment', 25, 5, 'מחסן IT'),
  ('NET-SW8', 'מתג רשת 8 יציאות', 'network', 'equipment', 3, 1, 'מחסן IT'),
  ('CBL-CAT6', 'כבל רשת CAT6', 'network', 'supply', 40, 10, 'מחסן IT'),
  ('FP-READER', 'קורא טביעות אצבע', 'access', 'equipment', 2, 1, 'מחסן ביטחון'),
  ('RFID-CARD', 'כרטיס עובד RFID', 'access', 'supply', 50, 15, 'מחסן ביטחון'),
  ('BELT-A42', 'רצועת הנעה A42', 'machinery', 'spare_part', 0, 2, 'מחסן אחזקה'),
  ('BRG-6205', 'מיסב 6205', 'machinery', 'spare_part', 8, 4, 'מחסן אחזקה'),
  ('LED-PANEL', 'פנל תאורת LED', 'electricity', 'spare_part', 10, 3, 'מחסן אחזקה'),
  ('AC-FILTER', 'מסנן למזגן', 'facilities', 'spare_part', 6, 2, 'מחסן אחזקה'),
  ('GLOVES', 'כפפות עבודה (זוג)', 'safety', 'supply', 100, 30, 'מחסן ראשי'),
  ('HELMET', 'קסדת מגן', 'safety', 'supply', 30, 10, 'מחסן ראשי'),
  ('PRN-TONER', 'טונר למדפסת', 'supplies', 'supply', 7, 3, 'מחסן ראשי')
) as v (sku, name_he, category, item_type, quantity, min_quantity, location)
join public.fault_categories c on c.code = v.category;

-- Demo employees (fictitious), delete before real use
insert into public.employees (employee_number, full_name, department, job_title, role) values
  ('DEMO-001', 'עובד לדוגמה', 'ייצור', 'מפעיל מכונה', 'employee'),
  ('DEMO-002', 'טכנאי לדוגמה', 'אחזקה', 'טכנאי', 'technician'),
  ('DEMO-003', 'מנהל לדוגמה', 'אחזקה', 'מנהל אחזקה', 'manager');

commit;
