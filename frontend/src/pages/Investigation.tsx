import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { getCustomer360 } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Search, AlertTriangle, Briefcase, TrendingUp } from 'lucide-react';

export default function Investigation() {
  const [customerId, setCustomerId] = useState('');
  const [customerData, setCustomerData] = useState<any>(null);

  const investigateMutation = useMutation({
    mutationFn: getCustomer360,
    onSuccess: (data) => {
      setCustomerData(data);
    },
  });

  const handleInvestigate = (e: React.FormEvent) => {
    e.preventDefault();
    if (customerId) {
      investigateMutation.mutate(customerId);
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-4xl font-bold mb-2">Customer Investigation</h1>
        <p className="text-muted-foreground">360° view of customer fraud profile</p>
      </div>

      <Card className="shadow-card">
        <CardHeader>
          <CardTitle>Search Customer</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleInvestigate} className="flex gap-4">
            <div className="flex-1 space-y-2">
              <Label htmlFor="customer-id">Customer ID</Label>
              <Input
                id="customer-id"
                value={customerId}
                onChange={(e) => setCustomerId(e.target.value)}
                placeholder="Enter customer ID"
                required
              />
            </div>
            <Button
              type="submit"
              className="bg-gradient-primary gap-2 mt-8"
              disabled={investigateMutation.isPending}
            >
              <Search className="h-4 w-4" />
              {investigateMutation.isPending ? 'Searching...' : 'Investigate'}
            </Button>
          </form>
        </CardContent>
      </Card>

      {customerData && (
        <>
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
            <Card className="shadow-card">
              <CardHeader>
                <CardTitle className="text-sm font-medium text-muted-foreground">
                  Total Alerts
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-3">
                  <div className="h-10 w-10 rounded-lg bg-gradient-danger flex items-center justify-center">
                    <AlertTriangle className="h-5 w-5 text-white" />
                  </div>
                  <div className="text-3xl font-bold">{customerData.summary?.total_alerts || 0}</div>
                </div>
              </CardContent>
            </Card>

            <Card className="shadow-card">
              <CardHeader>
                <CardTitle className="text-sm font-medium text-muted-foreground">
                  Open Cases
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-3">
                  <div className="h-10 w-10 rounded-lg bg-gradient-primary flex items-center justify-center">
                    <Briefcase className="h-5 w-5 text-white" />
                  </div>
                  <div className="text-3xl font-bold">{customerData.summary?.open_cases || 0}</div>
                </div>
              </CardContent>
            </Card>

            <Card className="shadow-card">
              <CardHeader>
                <CardTitle className="text-sm font-medium text-muted-foreground">
                  True Positives
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-3">
                  <div className="h-10 w-10 rounded-lg bg-gradient-success flex items-center justify-center">
                    <TrendingUp className="h-5 w-5 text-white" />
                  </div>
                  <div className="text-3xl font-bold">{customerData.summary?.true_positives || 0}</div>
                </div>
              </CardContent>
            </Card>

            <Card className="shadow-card">
              <CardHeader>
                <CardTitle className="text-sm font-medium text-muted-foreground">
                  Blocked Transactions
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-destructive">
                  {customerData.summary?.blocked_transactions || 0}
                </div>
              </CardContent>
            </Card>
          </div>

          <Card className="shadow-card">
            <CardHeader>
              <CardTitle>Recent Alerts</CardTitle>
            </CardHeader>
            <CardContent>
              {customerData.recent_alerts && customerData.recent_alerts.length > 0 ? (
                <div className="space-y-3">
                  {customerData.recent_alerts.map((alert: any, idx: number) => (
                    <div
                      key={idx}
                      className="flex items-center justify-between p-4 rounded-lg bg-card border border-border"
                    >
                      <div className="flex-1">
                        <p className="font-semibold">{alert.rule_name}</p>
                        <p className="text-sm text-muted-foreground">
                          Score: {alert.score} • {new Date(alert.created_at).toLocaleString()}
                        </p>
                      </div>
                      <Badge variant={alert.decision === 'block' ? 'destructive' : 'default'}>
                        {alert.decision}
                      </Badge>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-center text-muted-foreground py-8">No recent alerts</p>
              )}
            </CardContent>
          </Card>
        </>
      )}

      {!customerData && !investigateMutation.isPending && (
        <Card className="shadow-card">
          <CardContent className="flex flex-col items-center justify-center py-16 text-muted-foreground">
            <Search className="h-16 w-16 mb-4" />
            <p>Enter a customer ID to investigate</p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
