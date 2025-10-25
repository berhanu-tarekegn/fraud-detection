import { useQuery } from '@tanstack/react-query';
import { getDashboardSummary } from '@/lib/api';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { AlertTriangle, Briefcase, TrendingUp, DollarSign } from 'lucide-react';

export default function Dashboard() {
  const { data: summary, isLoading } = useQuery({
    queryKey: ['dashboard-summary'],
    queryFn: getDashboardSummary,
  });

  if (isLoading) {
    return <div className="flex items-center justify-center h-96">Loading dashboard...</div>;
  }

  const stats = [
    {
      title: 'Total Alerts',
      value: summary?.alerts?.total || 0,
      change: `${summary?.alerts?.today || 0} today`,
      icon: AlertTriangle,
      gradient: 'bg-gradient-danger',
    },
    {
      title: 'Open Cases',
      value: summary?.cases?.open || 0,
      change: `${summary?.cases?.total || 0} total`,
      icon: Briefcase,
      gradient: 'bg-gradient-primary',
    },
    {
      title: 'True Positives',
      value: summary?.dispositions?.true_positives || 0,
      change: `${summary?.dispositions?.false_positive_rate?.toFixed(1) || 0}% FP rate`,
      icon: TrendingUp,
      gradient: 'bg-gradient-success',
    },
    {
      title: 'Fraud Prevented',
      value: `$${(summary?.fraud_impact?.total_fraud_amount || 0).toLocaleString()}`,
      change: 'Total impact',
      icon: DollarSign,
      gradient: 'bg-gradient-success',
    },
  ];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-4xl font-bold mb-2">Dashboard</h1>
        <p className="text-muted-foreground">Real-time fraud intelligence overview</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <Card key={stat.title} className="shadow-card hover:shadow-glow transition-all duration-300">
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="text-sm font-medium text-muted-foreground">
                  {stat.title}
                </CardTitle>
                <div className={`h-10 w-10 rounded-lg ${stat.gradient} flex items-center justify-center`}>
                  <Icon className="h-5 w-5 text-white" />
                </div>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold">{stat.value}</div>
                <p className="text-xs text-muted-foreground mt-1">{stat.change}</p>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card className="shadow-card">
          <CardHeader>
            <CardTitle>Alert Status Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm">Open</span>
                <span className="font-bold text-warning">{summary?.alerts?.open || 0}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm">Total Today</span>
                <span className="font-bold">{summary?.alerts?.today || 0}</span>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="shadow-card">
          <CardHeader>
            <CardTitle>Case Resolution</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm">Open</span>
                <span className="font-bold text-primary">{summary?.cases?.open || 0}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm">Resolved Today</span>
                <span className="font-bold text-success">{summary?.cases?.resolved_today || 0}</span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card className="shadow-card">
        <CardHeader>
          <CardTitle>Disposition Accuracy</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-3 gap-6 text-center">
            <div>
              <div className="text-2xl font-bold text-success">
                {summary?.dispositions?.true_positives || 0}
              </div>
              <p className="text-sm text-muted-foreground mt-1">True Positives</p>
            </div>
            <div>
              <div className="text-2xl font-bold text-destructive">
                {summary?.dispositions?.false_positives || 0}
              </div>
              <p className="text-sm text-muted-foreground mt-1">False Positives</p>
            </div>
            <div>
              <div className="text-2xl font-bold">
                {summary?.dispositions?.false_positive_rate?.toFixed(1) || 0}%
              </div>
              <p className="text-sm text-muted-foreground mt-1">FP Rate</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
