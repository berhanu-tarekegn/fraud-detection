import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { evaluateRule, predictFraud, getAvailableMLModels } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Search, Brain, Play, AlertCircle, CheckCircle, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { getRules } from '@/lib/api';

export default function FraudCheck() {
  const [activeTab, setActiveTab] = useState('rules');
  
  // Rules-based state
  const [selectedRuleId, setSelectedRuleId] = useState('');
  const [context, setContext] = useState('{\n  "customer_id": "CUST-TEST-001",\n  "amount": 5000.00\n}');
  const [rulesResult, setRulesResult] = useState<any>(null);
  
  // AI-based state
  const [selectedModel, setSelectedModel] = useState('');
  const [selectedMethod, setSelectedMethod] = useState('smote');
  const [transactionJson, setTransactionJson] = useState('{\n  "Time": 0,\n  "Amount": 0,\n  "V1": 0,\n  "V2": 0,\n  "V3": 0,\n  "V4": 0,\n  "V5": 0\n}');
  const [aiResult, setAiResult] = useState<any>(null);

  const { data: rules } = useQuery({
    queryKey: ['rules'],
    queryFn: getRules,
  });

  const { data: availableModels } = useQuery({
    queryKey: ['available-ml-models'],
    queryFn: getAvailableMLModels,
  });

  const evaluateMutation = useMutation({
    mutationFn: ({ ruleId, data }: { ruleId: string; data: any }) => evaluateRule(ruleId, data),
    onSuccess: (data) => {
      setRulesResult(data);
      toast.success('Rule evaluated successfully');
    },
    onError: (error: any) => {
      toast.error(error.message || 'Evaluation failed');
    },
  });

  const aiPredictMutation = useMutation({
    mutationFn: predictFraud,
    onSuccess: (data) => {
      setAiResult(data);
      toast.success('AI prediction completed');
    },
    onError: (error: any) => {
      toast.error(error.message || 'AI prediction failed');
    },
  });

  const handleRulesEvaluate = () => {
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

  const handleAIPredict = () => {
    if (!selectedModel) {
      toast.error('Please select a model');
      return;
    }

    try {
      // Parse JSON string to transaction object
      const transaction = JSON.parse(transactionJson);
      
      // Validate that transaction is an object with numbers
      const validTransaction: Record<string, number> = {};
      for (const [key, value] of Object.entries(transaction)) {
        if (typeof value === 'number') {
          validTransaction[key] = value;
        } else {
          toast.error(`Invalid value for ${key}: must be a number`);
          return;
        }
      }

      aiPredictMutation.mutate({
        transaction: validTransaction,
        model_name: selectedModel,
        imbalance_method: selectedMethod,
      });
    } catch (err) {
      toast.error('Invalid JSON format. Please check your transaction data.');
    }
  };

  const publishedRules = rules?.filter((r: any) => r.status === 'published') || [];
  const availableModelsList = availableModels?.models?.filter(m => m.is_trained) || [];

  return (
    <div className="space-y-8">
      <div>
        <div className="flex items-center gap-3 mb-2">
          <div className="h-12 w-12 rounded-lg bg-gradient-primary flex items-center justify-center">
            <Search className="h-6 w-6 text-white" />
          </div>
          <div>
            <h1 className="text-4xl font-bold">Hybrid Fraud Detection</h1>
            <p className="text-muted-foreground">Comprehensive fraud detection using rules and AI</p>
          </div>
        </div>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="rules" className="gap-2">
            <div className="h-2 w-2 rounded-full bg-current" />
            Rules-Based Detection
          </TabsTrigger>
          <TabsTrigger value="ai" className="gap-2">
            <Brain className="h-4 w-4" />
            AI-Powered Analysis
          </TabsTrigger>
        </TabsList>

        {/* Rules-Based Detection Tab */}
        <TabsContent value="rules" className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="shadow-card">
              <CardHeader>
                <CardTitle>Rule Evaluation</CardTitle>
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
                  onClick={handleRulesEvaluate}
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
                {rulesResult ? (
                  <div className="space-y-4">
                    <div className="flex items-center gap-3 p-4 rounded-lg bg-card border border-border">
                      {rulesResult.match ? (
                        <CheckCircle className="h-8 w-8 text-success" />
                      ) : (
                        <AlertCircle className="h-8 w-8 text-muted-foreground" />
                      )}
                      <div className="flex-1">
                        <p className="font-semibold text-lg">
                          {rulesResult.match ? 'Rule Matched' : 'No Match'}
                        </p>
                        <p className="text-sm text-muted-foreground">
                          Score: {rulesResult.score} • Decision: {rulesResult.decision}
                        </p>
                      </div>
                      <Badge
                        variant={
                          rulesResult.decision === 'block'
                            ? 'destructive'
                            : rulesResult.decision === 'hold'
                            ? 'default'
                            : 'secondary'
                        }
                        className="text-lg px-4 py-2"
                      >
                        {rulesResult.decision}
                      </Badge>
                    </div>

                    {rulesResult.reasons && rulesResult.reasons.length > 0 && (
                      <div>
                        <h3 className="font-semibold mb-2">Reasons</h3>
                        <div className="space-y-2">
                          {rulesResult.reasons.map((reason: string, idx: number) => (
                            <div key={idx} className="flex items-center gap-2 text-sm">
                              <div className="h-2 w-2 rounded-full bg-primary" />
                              {reason}
                            </div>
                          ))}
                        </div>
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
        </TabsContent>

        {/* AI-Powered Analysis Tab */}
        <TabsContent value="ai" className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="shadow-card">
              <CardHeader>
                <CardTitle>AI Model Configuration</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label>Select Trained Model</Label>
                  <Select value={selectedModel} onValueChange={setSelectedModel}>
                    <SelectTrigger>
                      <SelectValue placeholder="Choose a trained model" />
                    </SelectTrigger>
                    <SelectContent>
                      {availableModelsList.map((model: any) => (
                        <SelectItem key={model.name} value={model.name}>
                          {model.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label>Imbalance Method</Label>
                  <Select value={selectedMethod} onValueChange={setSelectedMethod}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="smote">SMOTE</SelectItem>
                      <SelectItem value="adasyn">ADASYN</SelectItem>
                      <SelectItem value="borderline">Borderline</SelectItem>
                      <SelectItem value="none">None</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label>Transaction Data (JSON)</Label>
                  <Textarea
                    value={transactionJson}
                    onChange={(e) => setTransactionJson(e.target.value)}
                    className="font-mono text-sm"
                    rows={12}
                    placeholder='{\n  "Time": 0,\n  "Amount": 0,\n  "V1": 0,\n  "V2": 0,\n  ...\n  "V28": 0\n}'
                  />
                  <p className="text-xs text-muted-foreground">
                    Paste your transaction JSON here. Must include Time, Amount, and V1-V28 features.
                  </p>
                </div>

                <Button
                  onClick={handleAIPredict}
                  disabled={aiPredictMutation.isPending || !selectedModel}
                  className="w-full bg-gradient-primary gap-2"
                >
                  {aiPredictMutation.isPending ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Analyzing...
                    </>
                  ) : (
                    <>
                      <Brain className="h-4 w-4" />
                      Predict Fraud
                    </>
                  )}
                </Button>
              </CardContent>
            </Card>

            <Card className="shadow-card">
              <CardHeader>
                <CardTitle>AI Prediction Result</CardTitle>
              </CardHeader>
              <CardContent>
                {aiResult ? (
                  <div className="space-y-4">
                    <div className="flex items-center gap-3 p-4 rounded-lg bg-card border border-border">
                      {aiResult.prediction === 'fraud' ? (
                        <AlertCircle className="h-8 w-8 text-danger" />
                      ) : (
                        <CheckCircle className="h-8 w-8 text-success" />
                      )}
                      <div className="flex-1">
                        <p className="font-semibold text-lg">
                          {aiResult.prediction === 'fraud' ? 'Fraud Detected' : 'Legitimate Transaction'}
                        </p>
                        <p className="text-sm text-muted-foreground">
                          Fraud Probability: {(aiResult.fraud_probability * 100).toFixed(2)}%
                        </p>
                      </div>
                      <Badge
                        variant={aiResult.prediction === 'fraud' ? 'destructive' : 'default'}
                        className="text-lg px-4 py-2"
                      >
                        {aiResult.prediction}
                      </Badge>
                    </div>

                    <div>
                      <h3 className="font-semibold mb-2">Model Information</h3>
                      <div className="space-y-2 text-sm">
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">Model:</span>
                          <span className="font-medium">{aiResult.model_used}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">Method:</span>
                          <span className="font-medium capitalize">{selectedMethod}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">Threshold:</span>
                          <span className="font-medium">{aiResult.threshold}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="flex flex-col items-center justify-center py-16 text-muted-foreground">
                    <Brain className="h-16 w-16 mb-4" />
                    <p>Run an AI prediction to see results</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}

