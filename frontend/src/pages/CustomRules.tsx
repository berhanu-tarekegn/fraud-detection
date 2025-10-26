import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Plus,
  Edit,
  Trash2,
  Eye,
  Code,
  Shield,
  Calendar,
  User,
  AlertCircle,
} from 'lucide-react';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { toast } from 'sonner';

type RuleListItem = {
  rule_id: string;
  name: string;
  owner: string;
  status: string;
  version: number;
  created_at: string;
  updated_at: string;
};

const generateRuleId = () => {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) {
    return crypto.randomUUID();
  }
  return `rule-${Date.now()}`;
};

const mockCustomRules: RuleListItem[] = [
  {
    rule_id: '73e99b3a-425f-4869-8c07-3bc7afed6bb1',
    name: 'Large Transaction Watch',
    owner: 'fraud-ops',
    status: 'active',
    version: 4,
    created_at: '2024-01-05T10:15:00Z',
    updated_at: '2024-02-12T09:45:00Z',
  },
  {
    rule_id: 'f41d5a55-2a6f-4b6e-a3fa-3f87da8c4d18',
    name: 'High Risk Merchant',
    owner: 'merchant-review',
    status: 'published',
    version: 2,
    created_at: '2024-01-18T08:40:00Z',
    updated_at: '2024-02-14T12:00:00Z',
  },
  {
    rule_id: '0b2f6a4c-c1e9-4a59-9d8c-b6da61f2a3d9',
    name: 'Device Velocity Filter',
    owner: 'fraud-ops',
    status: 'draft',
    version: 1,
    created_at: '2024-02-10T11:05:00Z',
    updated_at: '2024-02-10T11:05:00Z',
  },
  {
    rule_id: 'f2b7d839-93da-4e30-a3a8-5d0a2f6e0d5c',
    name: 'Synthetic Identity Screen',
    owner: 'risk-intel',
    status: 'active',
    version: 3,
    created_at: '2023-12-15T09:00:00Z',
    updated_at: '2024-01-28T16:25:00Z',
  },
  {
    rule_id: '4a985c8d-6f91-4111-9c2a-65bcba65b9af',
    name: 'Account Age Threshold',
    owner: 'customer-ops',
    status: 'archived',
    version: 2,
    created_at: '2023-11-22T14:50:00Z',
    updated_at: '2024-01-11T10:10:00Z',
  },
  {
    rule_id: '8f76c35d-360f-471f-84a3-2e9a41f11373',
    name: 'Geo Velocity Guardrail',
    owner: 'fraud-ops',
    status: 'published',
    version: 5,
    created_at: '2024-01-02T07:30:00Z',
    updated_at: '2024-02-18T07:55:00Z',
  },
  {
    rule_id: '3c4b19a7-24bc-44ee-9ab0-dcbd551bd9e6',
    name: 'Dormant Account Alerting',
    owner: 'fraud-monitoring',
    status: 'active',
    version: 1,
    created_at: '2024-02-01T13:15:00Z',
    updated_at: '2024-02-16T17:25:00Z',
  },
  {
    rule_id: '1df9a6e0-1c9d-49e7-8f70-9f20e35aba5d',
    name: 'Card Not Present Burst',
    owner: 'fraud-ops',
    status: 'draft',
    version: 1,
    created_at: '2024-02-14T18:40:00Z',
    updated_at: '2024-02-14T18:40:00Z',
  },
];

const formatDateTime = (value: string) => new Date(value).toLocaleString();

export default function CustomRules() {
  const [rules, setRules] = useState<RuleListItem[]>(mockCustomRules);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isDetailsDialogOpen, setIsDetailsDialogOpen] = useState(false);
  const [selectedRule, setSelectedRule] = useState<RuleListItem | null>(null);
  const [editingRule, setEditingRule] = useState<RuleListItem | null>(null);

  const updateEditingRule = <K extends keyof RuleListItem>(field: K, value: RuleListItem[K]) => {
    setEditingRule((prev) => (prev ? { ...prev, [field]: value } : prev));
  };

  const handleDelete = (ruleId: string, ruleName: string) => {
    if (confirm(`Are you sure you want to delete "${ruleName}"?`)) {
      setRules(rules.filter((r) => r.rule_id !== ruleId));
      toast.success('Rule deleted successfully');
    }
  };

  const handleEdit = (rule: RuleListItem) => {
    setEditingRule({ ...rule });
    setIsDialogOpen(true);
  };

  const handleViewDetails = (rule: RuleListItem) => {
    setSelectedRule(rule);
    setIsDetailsDialogOpen(true);
  };

  const handleSave = () => {
    if (!editingRule) return;

    if (editingRule.rule_id) {
      setRules((prev) =>
        prev.map((rule) =>
          rule.rule_id === editingRule.rule_id
            ? {
                ...rule,
                name: editingRule.name,
                owner: editingRule.owner,
                status: editingRule.status,
                version: editingRule.version || rule.version,
                updated_at: new Date().toISOString(),
              }
            : rule,
        ),
      );
      toast.success('Rule updated successfully');
    } else {
      const now = new Date().toISOString();
      const newRule: RuleListItem = {
        rule_id: generateRuleId(),
        name: editingRule.name,
        owner: editingRule.owner,
        status: editingRule.status || 'draft',
        version: editingRule.version || 1,
        created_at: now,
        updated_at: now,
      };
      setRules((prev) => [...prev, newRule]);
      toast.success('Rule created successfully');
    }

    setIsDialogOpen(false);
    setEditingRule(null);
  };

  const handleCreate = () => {
    setEditingRule({
      rule_id: '',
      name: '',
      owner: '',
      status: 'draft',
      version: 1,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    });
    setIsDialogOpen(true);
  };

  const getStatusBadge = (status: string) => {
    const variants: Record<string, 'default' | 'secondary' | 'destructive' | 'outline'> = {
      published: 'default',
      active: 'default',
      draft: 'secondary',
      archived: 'outline',
    };

    return (
      <Badge variant={variants[status] || 'outline'} className="text-xs px-2 py-0.5">
        {status.toUpperCase()}
      </Badge>
    );
  };

  const activeRules = rules.filter((rule) => ['active', 'published'].includes(rule.status)).length;
  const draftRules = rules.filter((rule) => rule.status === 'draft').length;
  const averageVersion =
    rules.length > 0 ? (rules.reduce((sum, rule) => sum + rule.version, 0) / rules.length).toFixed(1) : '0.0';
  const latestUpdatedRule = rules.reduce<RuleListItem | null>((latest, rule) => {
    if (!latest) return rule;
    return new Date(rule.updated_at) > new Date(latest.updated_at) ? rule : latest;
  }, null);
  const latestUpdatedText = latestUpdatedRule ? formatDateTime(latestUpdatedRule.updated_at) : '—';

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-4xl font-bold mb-2 flex items-center gap-3">
            <Code className="h-10 w-10 text-primary" />
            Custom Rules
          </h1>
          <p className="text-muted-foreground">
            Manage custom fraud detection rules and configurations
          </p>
        </div>

        <Button onClick={handleCreate} className="bg-gradient-primary gap-2">
          <Plus className="h-4 w-4" />
          Create Rule
        </Button>
      </div>

      {/* Stats Cards */}
      <div className="grid gap-6 md:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Total Rules</CardTitle>
            <Code className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{rules.length}</div>
            <p className="text-xs text-muted-foreground mt-1">Avg version {averageVersion}</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Active &amp; Published</CardTitle>
            <Shield className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{activeRules}</div>
            <p className="text-xs text-muted-foreground mt-1">Ready for production</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Draft Rules</CardTitle>
            <AlertCircle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{draftRules}</div>
            <p className="text-xs text-muted-foreground mt-1">Awaiting validation</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Last Update</CardTitle>
            <Calendar className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-lg font-semibold">{latestUpdatedText}</div>
            <p className="text-xs text-muted-foreground mt-1">Most recent change</p>
          </CardContent>
        </Card>
      </div>

      {/* Data Table */}
      <Card>
        <CardHeader>
          <CardTitle>Custom Rules List</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Rule ID</TableHead>
                  <TableHead>Name</TableHead>
                  <TableHead>Owner</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Version</TableHead>
                  <TableHead>Created At</TableHead>
                  <TableHead>Updated At</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {rules.map((rule) => (
                  <TableRow key={rule.rule_id}>
                    <TableCell className="font-mono text-sm font-medium">
                      {rule.rule_id}
                    </TableCell>
                    <TableCell className="font-medium">{rule.name}</TableCell>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        <User className="h-3 w-3 text-muted-foreground" />
                        <span className="text-sm">{rule.owner}</span>
                      </div>
                    </TableCell>
                    <TableCell>{getStatusBadge(rule.status)}</TableCell>
                    <TableCell>
                      <span className="text-sm font-mono">v{rule.version}</span>
                    </TableCell>
                    <TableCell>
                      <div className="text-sm">
                        {new Date(rule.created_at).toLocaleString()}
                      </div>
                    </TableCell>
                    <TableCell>
                      <div className="text-sm">
                        {new Date(rule.updated_at ?? rule.created_at).toLocaleString()}
                      </div>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex items-center justify-end gap-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleViewDetails(rule)}
                        >
                          <Eye className="h-4 w-4" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => handleEdit(rule)}>
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDelete(rule.rule_id, rule.name)}
                        >
                          <Trash2 className="h-4 w-4 text-destructive" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>

      {/* Create/Edit Dialog */}
      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>{editingRule?.rule_id ? 'Edit Rule' : 'Create Rule'}</DialogTitle>
            <DialogDescription>
              {editingRule?.rule_id
                ? 'Update the custom rule configuration'
                : 'Create a new custom fraud detection rule'}
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="rule-name">Rule Name *</Label>
              <Input
                id="rule-name"
                value={editingRule?.name || ''}
                onChange={(e) => setEditingRule({ ...editingRule, name: e.target.value })}
                placeholder="e.g., High Amount Check"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="rule-owner">Owner *</Label>
              <Input
                id="rule-owner"
                value={editingRule?.owner || ''}
                onChange={(e) => updateEditingRule('owner', e.target.value)}
                placeholder="e.g., fraud-ops"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="rule-status">Status *</Label>
                <Input
                  id="rule-status"
                  value={editingRule?.status || ''}
                  onChange={(e) => updateEditingRule('status', e.target.value)}
                  placeholder="draft | active | published | archived"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="rule-version">Version</Label>
                <Input
                  id="rule-version"
                  type="number"
                  min="1"
                  value={editingRule?.version ?? 1}
                  onChange={(e) => updateEditingRule('version', parseInt(e.target.value, 10) || 1)}
                />
              </div>
            </div>

            {editingRule?.rule_id && (
              <div className="grid grid-cols-2 gap-4 rounded-lg border bg-muted/20 px-4 py-3 text-sm">
                <div>
                  <p className="text-xs text-muted-foreground">Created</p>
                  <p className="font-medium">{formatDateTime(editingRule.created_at)}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Last Updated</p>
                  <p className="font-medium">{formatDateTime(editingRule.updated_at)}</p>
                </div>
              </div>
            )}
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setIsDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleSave} className="bg-gradient-primary">
              {editingRule?.rule_id ? 'Update' : 'Create'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Details Dialog */}
      <Dialog open={isDetailsDialogOpen} onOpenChange={setIsDetailsDialogOpen}>
        <DialogContent className="max-w-3xl">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Code className="h-5 w-5" />
              Rule Details
            </DialogTitle>
            <DialogDescription>Complete information about the rule</DialogDescription>
          </DialogHeader>

          {selectedRule && (
            <div className="space-y-6 py-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label className="text-xs text-muted-foreground">Rule ID</Label>
                  <p className="text-sm font-mono font-medium">{selectedRule.rule_id}</p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Version</Label>
                  <p className="text-sm font-medium">v{selectedRule.version}</p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Owner</Label>
                  <p className="text-sm font-medium">{selectedRule.owner}</p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Status</Label>
                  <div className="mt-1">{getStatusBadge(selectedRule.status)}</div>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Created</Label>
                  <p className="text-sm font-medium">
                    {new Date(selectedRule.created_at).toLocaleDateString()}
                  </p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Last Updated</Label>
                  <p className="text-sm font-medium">
                    {new Date(selectedRule.updated_at).toLocaleDateString()}
                  </p>
                </div>
              </div>

              <div className="space-y-2">
                <Label className="text-xs text-muted-foreground">Description</Label>
                <p className="text-sm">{selectedRule.description}</p>
              </div>

              <div className="space-y-2">
                <Label className="text-xs text-muted-foreground">Pattern Type</Label>
                <code className="text-sm bg-muted px-3 py-2 rounded block">
                  {selectedRule.pattern_type}
                </code>
              </div>

              <div className="grid grid-cols-3 gap-4 pt-4 border-t">
                <div>
                  <Label className="text-xs text-muted-foreground">Severity</Label>
                  <div className="mt-1">{getSeverityBadge(selectedRule.severity)}</div>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Alert Count</Label>
                  <p className="text-sm font-bold text-primary">{selectedRule.alert_count}</p>
                </div>
                <div>
                  <Label className="text-xs text-muted-foreground">Precision</Label>
                  <p className="text-sm font-bold text-success">
                    {selectedRule.precision > 0 ? `${selectedRule.precision}%` : 'N/A'}
                  </p>
                </div>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
