import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { getRules, evaluateRule } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { Play, AlertCircle, CheckCircle } from 'lucide-react';
import { toast } from 'sonner';

export default function Evaluate() {
  const [selectedRuleId, setSelectedRuleId] = useState('');
  const [context, setContext] = useState('{\n  "customer_id": "CUST-TEST-001",\n  "amount": 5000.00\n}');
  const [result, setResult] = useState<any>(null);

  const { data: rules } = useQuery({
    queryKey: ['rules'],
    queryFn: getRules,
  });

  const evaluateMutation = useMutation({
    mutationFn: ({ ruleId, data }: { ruleId: string; data: any }) => evaluateRule(ruleId, data),
    onSuccess: (data) => {
      setResult(data);
      toast.success('Rule evaluated successfully');
    },
    onError: (error: any) => {
      toast.error(error.message || 'Evaluation failed');
    },
  });

  const handleEvaluate = () => {
    if (!selectedRuleId) {
      toast.error('Please select a rule');
      return;
    }

    try {
      const parsedContext = JSON.parse(context);
      evaluateMutation.mutate({
        ruleId: selectedRuleId,
        data: {
          context: parsedContext,
          features: {},
          persist: false,
        },
      });
    } catch (err) {
      toast.error('Invalid JSON format');
    }
  };

  const publishedRules = rules?.filter((r: any) => r.status === 'published') || [];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-4xl font-bold mb-2">Evaluate Rules</h1>
        <p className="text-muted-foreground">Test fraud rules against sample transactions</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="shadow-card">
          <CardHeader>
            <CardTitle>Test Configuration</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Select Rule</Label>
              <Select value={selectedRuleId} onValueChange={setSelectedRuleId}>
                <SelectTrigger>
                  <SelectValue placeholder="Choose a published rule" />
                </SelectTrigger>
                <SelectContent>
                  {publishedRules.map((rule: any) => (
                    <SelectItem key={rule.rule_id} value={rule.rule_id}>
                      {rule.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Transaction Context (JSON)</Label>
              <Textarea
                value={context}
                onChange={(e) => setContext(e.target.value)}
                className="font-mono text-sm"
                rows={12}
              />
            </div>

            <Button
              onClick={handleEvaluate}
              disabled={evaluateMutation.isPending || !selectedRuleId}
              className="w-full bg-gradient-primary gap-2"
            >
              <Play className="h-4 w-4" />
              {evaluateMutation.isPending ? 'Evaluating...' : 'Evaluate Rule'}
            </Button>
          </CardContent>
        </Card>

        <Card className="shadow-card">
          <CardHeader>
            <CardTitle>Evaluation Result</CardTitle>
          </CardHeader>
          <CardContent>
            {result ? (
              <div className="space-y-4">
                <div className="flex items-center gap-3 p-4 rounded-lg bg-card border border-border">
                  {result.match ? (
                    <CheckCircle className="h-8 w-8 text-success" />
                  ) : (
                    <AlertCircle className="h-8 w-8 text-muted-foreground" />
                  )}
                  <div className="flex-1">
                    <p className="font-semibold text-lg">
                      {result.match ? 'Rule Matched' : 'No Match'}
                    </p>
                    <p className="text-sm text-muted-foreground">
                      Score: {result.score} • Decision: {result.decision}
                    </p>
                  </div>
                  <Badge
                    variant={
                      result.decision === 'block'
                        ? 'destructive'
                        : result.decision === 'hold'
                        ? 'default'
                        : 'secondary'
                    }
                    className="text-lg px-4 py-2"
                  >
                    {result.decision}
                  </Badge>
                </div>

                {result.reasons && result.reasons.length > 0 && (
                  <div>
                    <h3 className="font-semibold mb-2">Reasons</h3>
                    <div className="space-y-2">
                      {result.reasons.map((reason: string, idx: number) => (
                        <div key={idx} className="flex items-center gap-2 text-sm">
                          <div className="h-2 w-2 rounded-full bg-primary" />
                          {reason}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {result.evidence && (
                  <div>
                    <h3 className="font-semibold mb-2">Evidence</h3>
                    <pre className="p-4 rounded-lg bg-muted text-xs overflow-auto">
                      {JSON.stringify(result.evidence, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center py-16 text-muted-foreground">
                <Play className="h-16 w-16 mb-4" />
                <p>Run an evaluation to see results</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
