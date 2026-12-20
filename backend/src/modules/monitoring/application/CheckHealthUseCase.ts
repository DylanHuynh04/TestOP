import { ComponentHealth, SystemHealthReport } from "../domain/HealthStatus";

export interface PostgresHealthPort {
  check(): Promise<ComponentHealth>;
}

export interface AiServiceHealthPort {
  check(): Promise<{ aiService: ComponentHealth; vectorStore: ComponentHealth }>;
}

export class CheckHealthUseCase {
  constructor(
    private readonly postgresHealth: PostgresHealthPort,
    private readonly aiServiceHealth: AiServiceHealthPort
  ) {}

  async execute(): Promise<SystemHealthReport> {
    const [postgres, ai] = await Promise.all([
      this.postgresHealth.check(),
      this.aiServiceHealth.check(),
    ]);

    const allOk = postgres.status === "ok" && ai.aiService.status === "ok";

    return {
      status: allOk ? "ok" : "degraded",
      timestamp: new Date().toISOString(),
      services: {
        node: { status: "ok" },
        postgres,
        aiService: ai.aiService,
        vectorStore: ai.vectorStore,
      },
    };
  }
}

