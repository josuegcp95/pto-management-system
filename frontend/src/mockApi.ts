import type {
  User,
  PTOBalance,
  PTOStatus,
  PTORequest,
  PTORequestList,
  CreatePTORequest,
  PTOReview,
  PTOReviewResult,
  AIChatResponse,
} from "./types";

// Demonstration data only. Nothing is saved to the backend.

const mockUser: User = {
  employee_id: 215,
  name: "Alex Morgan",
  email: "employee@example.com",
  role: "employee",
  manager_id: 310,
};


let requests: PTORequest[] = [
  {
    request_id: 1042,
    employee_id: 215,
    employee_name: "Alex Morgan",
    start_date: "2026-11-18",
    end_date: "2026-11-20",
    hours: 24,
    reason: "Vacation",
    status: "pending",
    flags: [],
    created_at: "2026-11-10T14:00:00Z",
  },
  {
    request_id: 1043,
    employee_id: 215,
    employee_name: "Alex Morgan",
    start_date: "2026-11-25",
    end_date: "2026-11-27",
    hours: 24,
    reason: "Family event",
    status: "approved",
    flags: [],
    created_at: "2026-11-09T10:00:00Z",
  },
  {
    request_id: 1044,
    employee_id: 216,
    employee_name: "Jordan Lee",
    start_date: "2026-11-23",
    end_date: "2026-11-27",
    hours: 24,
    reason: "Thanksgiving holiday",
    status: "pending",
    flags: [
      {
        code: "SHORT_NOTICE",
        message: "Submitted with less than 7 days' notice.",
      },
    ],
    created_at: "2026-11-15T09:00:00Z",
  },
  {
    request_id: 1045,
    employee_id: 217,
    employee_name: "Taylor Smith",
    start_date: "2026-12-03",
    end_date: "2026-12-04",
    hours: 16,
    reason: "Personal time",
    status: "pending",
    flags: [
      {
        code: "INSUFFICIENT_BALANCE",
        message: "Request exceeds available PTO balance.",
      },
    ],
    created_at: "2026-11-14T11:00:00Z",
  },
];


export async function mockGetCurrentUser(): Promise<User> {
  return mockUser;
}

export async function mockLogin(
  email: string,
  password: string
): Promise<{
  access_token: string;
  token_type: string;
  user: User;
}> {
  if (!email.trim() || !password.trim()) {
    throw new Error("Email and password are required.");
  }

  const role = email.toLowerCase().startsWith("manager@")
    ? "manager"
    : "employee";

  const user: User = {
    employee_id: role === "manager" ? 310 : 215,
    name: role === "manager" ? "Demo Manager" : "Alex Morgan",
    email,
    role,
    manager_id: role === "manager" ? null : 310,
  };

  return {
    access_token: "mock-demo-token",
    token_type: "bearer",
    user,
  };
}

// Replace mockGetPTOBalance() with mutable balance state + getter:
let mockBalance: PTOBalance = {
  employee_id: 215,
  total_hours: 120,
  used_hours: 40,
  pending_hours: 24, // matches Alex Morgan's pending 24h request (#1042)
  available_hours: 56,
};

export async function mockGetPTOBalance(): Promise<PTOBalance> {
  return { ...mockBalance };
}

export async function mockCreatePTORequest(
  request: CreatePTORequest
): Promise<PTORequest> {
  if (request.start_date > request.end_date) {
    throw new Error("Start date must be before end date.");
  }

  if ((request.reason?.length ?? 0) > 500) {
    throw new Error("Reason cannot exceed 500 characters.");
  }


const newRequest: PTORequest = {
  request_id: Math.max(0, ...requests.map(r => r.request_id)) + 1,
  employee_id: mockUser.employee_id,
  ...request,
  employee_name: mockUser.name,
  hours: 0,
  status: "pending",
  flags: [],
  created_at: new Date().toISOString(),
};


  requests = [...requests, newRequest];
  return newRequest;
}

export async function mockGetPTORequests(
  status?: PTOStatus,
  limit = 20,
  offset = 0
): Promise<PTORequestList> {
  const filtered = status
    ? requests.filter(r => r.status === status)
    : requests;

  return {
    requests: filtered.slice(offset, offset + limit),
    total: filtered.length,
    limit,
    offset,
  };
}

export async function mockGetPTORequest(
  requestId: number
): Promise<PTORequest> {
  const request = requests.find(r => r.request_id === requestId);

  if (!request) {
    throw new Error("PTO request not found.");
  }

  return request;
}

export async function mockReviewPTORequest(
  requestId: number,
  decision: PTOReview
): Promise<PTOReviewResult> {
  const request = requests.find(r => r.request_id === requestId);

  if (!request) {
    throw new Error("PTO request not found.");
  }

  if (request.status !== "pending") {
    throw new Error("This request has already been reviewed.");
  }

  request.status = decision.decision;
  request.manager_comment = decision.manager_comment?.trim() || null;

  return {
    request_id: requestId,
    status: decision.decision,
    reviewed_by: 310,
    reviewed_at: new Date().toISOString(),
  };
}

export async function mockCancelPTORequest(
  requestId: number
): Promise<void> {
  const request = requests.find((r) => r.request_id === requestId);

  if (!request) {
    throw new Error("PTO request not found.");
  }

  if (request.employee_id !== mockUser.employee_id) {
    throw new Error("You can only cancel your own PTO requests.");
  }

  if (request.status !== "pending") {
    throw new Error("Only pending PTO requests can be cancelled.");
  }

  requests = requests.filter((r) => r.request_id !== requestId);

  mockBalance = {
    ...mockBalance,
    pending_hours: Math.max(0, mockBalance.pending_hours - request.hours),
  };
  mockBalance.available_hours =
    mockBalance.total_hours - mockBalance.used_hours - mockBalance.pending_hours;
}

export async function mockSendAIMessage(
  message: string
): Promise<AIChatResponse> {
  if (!message.trim() || message.length > 2000) {
    throw new Error("Message must contain 1 to 2000 characters.");
  }

  return {
    response:
      "This is a demonstration response. The AI assistant is not connected.",
    source: "mock",
    requires_human_review: true,
  };
}
