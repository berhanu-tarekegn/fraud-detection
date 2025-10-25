import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getRules, createRule, publishRule, deleteRule } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogDescription } from '@/components/ui/dialog';
import { Plus, Play, Trash2, FileText, Code, Settings, Shield, Table, Save, Eye } from 'lucide-react';
import { toast } from 'sonner';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

// Sample rule template
const SAMPLE_RULE_TEMPLATE = {
  name: 'Sample_Fraud_Detection_Rule',
  owner: 'fraud-team',
  tenant_scope: ['*'],
  dsl: {
    schema: {
      primary_key: ['customer_id', 'tenant_id'],
      columns: [
        { name: 'customer_id', type: 'string', source: 'context.customer_id', required: true },
        { name: 'tenant_id', type: 'string', source: 'context.tenant_id', required: true },
        { name: 'national_id', type: 'string', source: 'apps.national_id' },
        { name: 'age_years', type: 'int', source: 'apps.age_years' },
      ],
    },
    patterns: {
      library: [
        {
          id: 'AGE_SUSPICIOUS',
          kind: 'atomic',
          expr: { '>': [{ var: 'age_years' }, 100] },
          severity: 60,
          reason: 'AGE_OUT_OF_RANGE',
        },
      ],
      formula: { or: [{ var: 'AGE_SUSPICIOUS' }] },
    },
    external: { features: [] },
    scoring: {
      mode: 'max',
      weights: {},
      thresholds: { allow: 0, step_up: 60, hold: 75, block: 85 },
    },
    table: { include: ['customer_id', 'tenant_id', 'national_id', 'age_years'] },
  },
};

export default function Rules() {
  const queryClient = useQueryClient();
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [creationMode, setCreationMode] = useState<'json' | 'form'>('json');
  const [ruleJson, setRuleJson] = useState(JSON.stringify(SAMPLE_RULE_TEMPLATE, null, 2));

  const { data: rules, isLoading } = useQuery({
    queryKey: ['rules'],
    queryFn: getRules,
  });

  const createMutation = useMutation({
    mutationFn: createRule,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rules'] });
      toast.success('Rule created successfully');
      setIsDialogOpen(false);
      setRuleJson(JSON.stringify(SAMPLE_RULE_TEMPLATE, null, 2));
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to create rule');
    },
  });

  const publishMutation = useMutation({
    mutationFn: publishRule,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rules'] });
      toast.success('Rule published successfully');
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to publish rule');
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteRule,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rules'] });
      toast.success('Rule deleted');
    },
  });

  const handleCreateRule = (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const ruleData = JSON.parse(ruleJson);
      createMutation.mutate(ruleData);
    } catch (err) {
      toast.error('Invalid JSON. Please check your rule configuration.');
    }
  };

  const validateJson = () => {
    try {
      const parsed = JSON.parse(ruleJson);
      toast.success('JSON is valid!');
      return parsed;
    } catch (err: any) {
      toast.error(`JSON Error: ${err.message}`);
      return null;
    }
  };

  const loadTemplate = (template: string) => {
    const templates: Record<string, any> = {
      basic: SAMPLE_RULE_TEMPLATE,
      identity_check: {
        name: 'Identity_Duplicate_Check',
        owner: 'fraud-team',
        tenant_scope: ['*'],
        dsl: {
          schema: {
            primary_key: ['customer_id', 'tenant_id'],
            columns: [
              { name: 'customer_id', type: 'string', source: 'context.customer_id', required: true },
              { name: 'tenant_id', type: 'string', source: 'context.tenant_id', required: true },
              { name: 'national_id', type: 'string', source: 'apps.national_id' },
              { name: 'phone_number', type: 'string', source: 'apps.phone_number' },
            ],
          },
          patterns: {
            library: [
              {
                id: 'DUPLICATE_NATIONAL_ID',
                kind: 'feature',
                expr: { '>=': [{ var: 'features.id_duplicate_count' }, 2] },
                severity: 85,
                reason: 'DUPLICATE_NATIONAL_ID_DETECTED',
              },
            ],
            formula: { or: [{ var: 'DUPLICATE_NATIONAL_ID' }] },
          },
          external: {
            features: [
              {
                provider: 'CustomerIdentityProvider',
                cache_ttl_sec: 900,
                payload: { national_id: '{national_id}' },
              },
            ],
          },
          scoring: {
            mode: 'max',
            weights: {},
            thresholds: { allow: 0, step_up: 60, hold: 75, block: 85 },
          },
          table: { include: ['customer_id', 'tenant_id', 'national_id', 'phone_number'] },
        },
      },
      age_verification: {
        name: 'Age_Verification_Rule',
        owner: 'fraud-team',
        tenant_scope: ['*'],
        dsl: {
          schema: {
            primary_key: ['customer_id'],
            columns: [
              { name: 'customer_id', type: 'string', source: 'context.customer_id', required: true },
              { name: 'age_years', type: 'int', source: 'apps.age_years' },
              { name: 'loan_amount', type: 'float', source: 'apps.loan_amount' },
            ],
          },
          patterns: {
            library: [
              {
                id: 'AGE_TOO_YOUNG',
                kind: 'atomic',
                expr: { '<': [{ var: 'age_years' }, 18] },
                severity: 100,
                reason: 'UNDERAGE_APPLICANT',
              },
              {
                id: 'AGE_SUSPICIOUS',
                kind: 'atomic',
                expr: { '>': [{ var: 'age_years' }, 100] },
                severity: 75,
                reason: 'AGE_OUT_OF_RANGE',
              },
            ],
            formula: { or: [{ var: 'AGE_TOO_YOUNG' }, { var: 'AGE_SUSPICIOUS' }] },
          },
          external: { features: [] },
          scoring: {
            mode: 'max',
            weights: {},
            thresholds: { allow: 0, step_up: 60, hold: 75, block: 85 },
          },
          table: { include: ['customer_id', 'age_years', 'loan_amount'] },
        },
      },
    };

    if (templates[template]) {
      setRuleJson(JSON.stringify(templates[template], null, 2));
      toast.success(`Loaded ${template} template`);
    }
  };

  if (isLoading) {
    return <div className="flex items-center justify-center h-96">Loading rules...</div>;
  }

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-4xl font-bold mb-2">Fraud Rules</h1>
          <p className="text-muted-foreground">Create and manage fraud detection rules</p>
        </div>

        <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
          <DialogTrigger asChild>
            <Button className="bg-gradient-primary gap-2">
              <Plus className="h-4 w-4" />
              Create Rule
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-6xl max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2">
                <Shield className="h-5 w-5" />
                Create Fraud Detection Rule
              </DialogTitle>
              <DialogDescription>
                Define a new rule using JSON configuration. Use templates to get started quickly.
              </DialogDescription>
            </DialogHeader>

            <form onSubmit={handleCreateRule} className="space-y-6">
              {/* Template Selection */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-sm font-medium">Quick Start Templates</CardTitle>
                  <CardDescription>Load a pre-configured template to get started</CardDescription>
                </CardHeader>
                <CardContent className="flex gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => loadTemplate('basic')}
                  >
                    Basic Rule
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => loadTemplate('identity_check')}
                  >
                    Identity Duplicate Check
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => loadTemplate('age_verification')}
                  >
                    Age Verification
                  </Button>
                </CardContent>
              </Card>

              {/* JSON Editor */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <Label htmlFor="rule-json" className="text-base font-semibold">
                    Rule Configuration (JSON)
                  </Label>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={validateJson}
                    className="gap-2"
                  >
                    <Eye className="h-4 w-4" />
                    Validate JSON
                  </Button>
                </div>
                <Textarea
                  id="rule-json"
                  value={ruleJson}
                  onChange={(e) => setRuleJson(e.target.value)}
                  className="font-mono text-xs min-h-[500px]"
                  placeholder="Enter rule JSON configuration..."
                />
                <div className="bg-muted p-3 rounded-md text-xs space-y-1">
                  <p className="font-semibold">Rule Structure:</p>
                  <ul className="list-disc list-inside space-y-1 text-muted-foreground">
                    <li><strong>name:</strong> Unique rule identifier</li>
                    <li><strong>owner:</strong> Team or person responsible</li>
                    <li><strong>tenant_scope:</strong> Array of tenant IDs or ["*"] for all</li>
                    <li><strong>dsl.schema:</strong> Define data columns and primary keys</li>
                    <li><strong>dsl.patterns:</strong> Fraud detection patterns and formula</li>
                    <li><strong>dsl.external:</strong> External provider integrations</li>
                    <li><strong>dsl.scoring:</strong> Scoring mode and thresholds</li>
                    <li><strong>dsl.table:</strong> Columns to persist in rule table</li>
                  </ul>
                </div>
              </div>

              {/* Documentation Panel */}
              <Card className="bg-blue-50 dark:bg-blue-950 border-blue-200 dark:border-blue-800">
                <CardHeader>
                  <CardTitle className="text-sm font-medium flex items-center gap-2">
                    <Code className="h-4 w-4" />
                    JsonLogic Pattern Examples
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-2 text-xs">
                  <div>
                    <p className="font-semibold mb-1">Greater Than:</p>
                    <code className="bg-white dark:bg-gray-800 p-2 rounded block">
                      {`{ ">": [{"var": "age_years"}, 100] }`}
                    </code>
                  </div>
                  <div>
                    <p className="font-semibold mb-1">And Condition:</p>
                    <code className="bg-white dark:bg-gray-800 p-2 rounded block">
                      {`{ "and": [{"var": "PATTERN1"}, {"var": "PATTERN2"}] }`}
                    </code>
                  </div>
                  <div>
                    <p className="font-semibold mb-1">Or Condition:</p>
                    <code className="bg-white dark:bg-gray-800 p-2 rounded block">
                      {`{ "or": [{"var": "PATTERN1"}, {"var": "PATTERN2"}] }`}
                    </code>
                  </div>
                  <div>
                    <p className="font-semibold mb-1">In Array:</p>
                    <code className="bg-white dark:bg-gray-800 p-2 rounded block">
                      {`{ "in": [{"var": "status"}, ["blocked", "suspended"]] }`}
                    </code>
                  </div>
                </CardContent>
              </Card>

              {/* Action Buttons */}
              <div className="flex gap-3 justify-end">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setIsDialogOpen(false)}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  className="bg-gradient-primary gap-2"
                  disabled={createMutation.isPending}
                >
                  <Save className="h-4 w-4" />
                  {createMutation.isPending ? 'Creating...' : 'Create Rule'}
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      <div className="grid gap-6">
        {rules?.map((rule: any) => (
          <Card key={rule.rule_id} className="shadow-card hover:shadow-lg transition-shadow">
            <CardHeader>
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3 flex-1">
                  <div className="h-12 w-12 rounded-lg bg-gradient-primary flex items-center justify-center">
                    <Shield className="h-6 w-6 text-white" />
                  </div>
                  <div className="flex-1">
                    <CardTitle className="text-xl">{rule.name}</CardTitle>
                    <div className="flex items-center gap-3 mt-2 text-sm text-muted-foreground">
                      <span className="flex items-center gap-1">
                        <FileText className="h-3 w-3" />
                        Owner: {rule.owner}
                      </span>
                      <span>•</span>
                      <span>Version: v{rule.version}</span>
                      <span>•</span>
                      <span className="text-xs">
                        {new Date(rule.created_at).toLocaleDateString()}
                      </span>
                    </div>
                  </div>
                </div>
                <div className="flex gap-2 items-center">
                  <Badge
                    variant={
                      rule.status === 'published'
                        ? 'default'
                        : rule.status === 'draft'
                        ? 'secondary'
                        : 'outline'
                    }
                    className="text-xs px-3 py-1"
                  >
                    {rule.status.toUpperCase()}
                  </Badge>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="flex gap-2">
                {rule.status === 'draft' && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => publishMutation.mutate(rule.rule_id)}
                    className="gap-2"
                    disabled={publishMutation.isPending}
                  >
                    <Play className="h-4 w-4" />
                    Publish Rule
                  </Button>
                )}
                {rule.status === 'published' && (
                  <Badge variant="outline" className="gap-1">
                    <Play className="h-3 w-3" />
                    Active & Running
                  </Badge>
                )}
                <div className="flex-1" />
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    if (confirm(`Are you sure you want to delete rule "${rule.name}"?`)) {
                      deleteMutation.mutate(rule.rule_id);
                    }
                  }}
                  className="gap-2"
                  disabled={deleteMutation.isPending}
                >
                  <Trash2 className="h-4 w-4" />
                  Delete
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {rules?.length === 0 && (
        <Card className="shadow-card">
          <CardContent className="flex flex-col items-center justify-center py-16">
            <Shield className="h-16 w-16 text-muted-foreground mb-4" />
            <h3 className="text-xl font-semibold mb-2">No Fraud Rules Yet</h3>
            <p className="text-muted-foreground mb-6 max-w-md text-center">
              Create your first fraud detection rule to start monitoring transactions and identifying suspicious patterns
            </p>
            <div className="bg-muted p-4 rounded-lg max-w-2xl space-y-3 text-sm">
              <p className="font-semibold">Getting Started:</p>
              <ol className="list-decimal list-inside space-y-2 text-muted-foreground">
                <li>Click "Create Rule" and choose a template to get started</li>
                <li>Customize the rule configuration in JSON format</li>
                <li>Define patterns, thresholds, and external data sources</li>
                <li>Save the rule as a draft</li>
                <li>Publish the rule to activate fraud detection</li>
              </ol>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
