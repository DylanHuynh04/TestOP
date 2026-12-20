export type ComponentState = "ok" | "degraded" | "error" | "unconfigured";

export interface ComponentHealth {
  status: ComponentState;
  detail?: string;
  meta?: Record<string, unknown>;
}

export interface SystemHealthReport {
  status: "ok" | "degraded";
  timestamp: string;
  services: {
    node: ComponentHealth;
    postgres: ComponentHealth;
    aiService: ComponentHealth;
    vectorStore: ComponentHealth;
  };
}

