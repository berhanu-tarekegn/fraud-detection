import { useQuery } from '@tanstack/react-query';
import { getDispositionSummary } from '@/lib/api';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { CheckCircle, TrendingUp } from 'lucide-react';

export default function Dispositions() {
  const { data: summary, isLoading } = useQuery({
    queryKey: ['disposition-summary'],
    queryFn: () => getDispositionSummary(30),
  });

  if (isLoading) {
    return <div className="flex items-center justify-center h-96">Loading dispositions...</div>;
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-4xl font-bold mb-2">Disposition Tracking</h1>
        <p className="text-muted-foreground">Track true positives and false positives</p>
      </div>

      <div className="grid gap-6 md:grid-cols-3">
        <Card className="shadow-card">
          <CardHeader>
            <CardTitle className="text-sm font-medium text-muted-foreground">
              True Positives
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-3">
              <div className="h-12 w-12 rounded-lg bg-gradient-success flex items-center justify-center">
                <CheckCircle className="h-6 w-6 text-white" />
              </div>
              <div className="text-3xl font-bold">{summary?.breakdown?.true_positive || 0}</div>
            </div>
          </CardContent>
        </Card>

        <Card className="shadow-card">
          <CardHeader>
            <CardTitle className="text-sm font-medium text-muted-foreground">
              False Positives
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-3">
              <div className="h-12 w-12 rounded-lg bg-gradient-danger flex items-center justify-center">
                <CheckCircle className="h-6 w-6 text-white" />
              </div>
              <div className="text-3xl font-bold">{summary?.breakdown?.false_positive || 0}</div>
            </div>
          </CardContent>
        </Card>

        <Card className="shadow-card">
          <CardHeader>
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Unable to Determine
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-3">
              <div className="h-12 w-12 rounded-lg bg-muted flex items-center justify-center">
                <CheckCircle className="h-6 w-6 text-foreground" />
              </div>
              <div className="text-3xl font-bold">
                {summary?.breakdown?.unable_to_determine || 0}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card className="shadow-card">
        <CardHeader>
          <CardTitle>Performance Metrics</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid gap-6 md:grid-cols-2">
            <div className="p-6 rounded-lg bg-card border border-border">
              <div className="flex items-center justify-between mb-2">
                <span className="text-muted-foreground">Precision Rate</span>
                <TrendingUp className="h-5 w-5 text-success" />
              </div>
              <div className="text-3xl font-bold">
                {summary?.rates?.precision?.toFixed(1) || 0}%
              </div>
              <p className="text-sm text-muted-foreground mt-1">
                TP / (TP + FP)
              </p>
            </div>

            <div className="p-6 rounded-lg bg-card border border-border">
              <div className="flex items-center justify-between mb-2">
                <span className="text-muted-foreground">False Positive Rate</span>
                <TrendingUp className="h-5 w-5 text-warning" />
              </div>
              <div className="text-3xl font-bold">
                {summary?.rates?.false_positive_rate?.toFixed(1) || 0}%
              </div>
              <p className="text-sm text-muted-foreground mt-1">
                FP / (TP + FP)
              </p>
            </div>
          </div>

          <div className="mt-6 p-6 rounded-lg bg-gradient-success/10 border border-success/20">
            <h3 className="font-semibold mb-2">Total Fraud Prevented</h3>
            <div className="text-3xl font-bold text-success">
              ${(summary?.total_fraud_amount || 0).toLocaleString()}
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
