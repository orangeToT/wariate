export interface Group {
  id: string;
  name: string;
}

export interface Department {
  id: string;
  name: string;
}

export interface Member {
  id: number;
  name: string;
  group: Group;
}

export interface Assignment {
  id: number;
  member: Member;
  assigned_at: string;
}

export type AvailabilityStatus = 0 | 1 | 2 | 10;
// 0: CANNOT_WORK, 1: CAN_WORK, 2: NOT_CANNOT_WORK, 10: UNSET

export interface Availability {
  id: number;
  member: Member;
  status: AvailabilityStatus;
}

export interface Job {
  id: number;
  name: string;
  required_member_count: number;
  start_datetime: string;
  end_datetime: string | null;
  sub_job: number | null;
  assignments: Assignment[];
  availabilities: Availability[];
}

export interface JobTable {
  id: string;
  name: string;
  start_date: string;
  end_date: string | null;
  is_active: boolean;
  group: string;
  department: string;
  jobs: Job[];
}

export interface TokenResponse {
  access: string;
  refresh: string;
}
