import { useQuery } from '@tanstack/react-query';
import { getAlertMetrics, getCaseMetrics, getTopRules } from '@/lib/api';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { BarChart3, TrendingUp, FileText } from 'lucide-react';

export default function Metrics() {
  const { data: alertMetrics } = useQuery({
    queryKey: ['alert-metrics'],
    queryFn: () => getAlertMetrics(7),
  });

  const { data: caseMetrics } = useQuery({
    queryKey: ['case-metrics'],
    queryFn: () => getCaseMetrics(7),
  });

  const { data: topRules } = useQuery({
    queryKey: ['top-rules'],
    queryFn: () => getTopRules(7, 10),
  });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-4xl font-bold mb-2">Analytics & Metrics</h1>
        <p className="text-muted-foreground">Performance insights and trends</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card className="shadow-card">
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-lg bg-gradient-danger flex items-center justify-center">
                <BarChart3 className="h-5 w-5 text-white" />
              </div>
              <CardTitle>Alert Distribution (7 Days)</CardTitle>
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-sm">Total Alerts</span>
                <span className="font-bold text-2xl">{alertMetrics?.total_alerts || 0}</span>
              </div>

              <div className="space-y-2">
                <h4 className="font-semibold text-sm">By Decision</h4>
                <div className="grid grid-cols-2 gap-2">
                  {alertMetrics?.by_decision &&
                    Object.entries(alertMetrics.by_decision).map(([key, value]) => (
                      <div key={key} className="flex items-center justify-between p-2 rounded bg-muted">
                        <span className="text-sm capitalize">{key}</span>
                        <Badge variant="outline">{value as number}</Badge>
                      </div>
                    ))}
                </div>
              </div>

              <div className="pt-4 border-t border-border">
                <div className="flex items-center justify-between">
                  <span className="text-sm">Average Score</span>
                  <span className="font-bold text-xl">{alertMetrics?.avg_score?.toFixed(1) || 0}</span>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="shadow-card">
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-lg bg-gradient-primary flex items-center justify-center">
                <TrendingUp className="h-5 w-5 text-white" />
              </div>
              <CardTitle>Case Metrics (7 Days)</CardTitle>
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-sm">Total Cases</span>
                <span className="font-bold text-2xl">{caseMetrics?.total_cases || 0}</span>
              </div>

              <div className="space-y-2">
                <h4 className="font-semibold text-sm">By Status</h4>
                <div className="grid grid-cols-2 gap-2">
                  {caseMetrics?.by_status &&
                    Object.entries(caseMetrics.by_status).map(([key, value]) => (
                      <div key={key} className="flex items-center justify-between p-2 rounded bg-muted">
                        <span className="text-sm capitalize">{key}</span>
                        <Badge variant="outline">{value as number}</Badge>
                      </div>
                    ))}
                </div>
              </div>

              <div className="pt-4 border-t border-border">
                <div className="flex items-center justify-between">
                  <span className="text-sm">Avg Resolution Time</span>
                  <span className="font-bold text-xl">
                    {caseMetrics?.avg_resolution_time_minutes?.toFixed(0) || 0}m
                  </span>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card className="shadow-card">
        <CardHeader>
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-gradient-success flex items-center justify-center">
              <FileText className="h-5 w-5 text-white" />
            </div>
            <CardTitle>Top Rules by Alert Volume</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          {topRules?.top_rules && topRules.top_rules.length > 0 ? (
            <div className="space-y-3">
              {topRules.top_rules.map((rule: any, idx: number) => (
                <div
                  key={idx}
                  className="flex items-center justify-between p-4 rounded-lg bg-card border border-border"
                >
                  <div className="flex-1">
                    <p className="font-semibold">{rule.rule_name}</p>
                    <p className="text-sm text-muted-foreground">
                      Avg Score: {rule.avg_score?.toFixed(1)}
                    </p>
                  </div>
                  <Badge variant="default" className="text-lg px-4 py-2">
                    {rule.alert_count}
                  </Badge>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-center text-muted-foreground py-8">No data available</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
