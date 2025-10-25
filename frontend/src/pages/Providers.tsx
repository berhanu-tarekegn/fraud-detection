import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getProviders, createProvider, deleteProvider, toggleProvider, testDatabaseConnection } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogDescription } from '@/components/ui/dialog';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Plus, Trash2, Power, Database, Globe, TestTube, CheckCircle, XCircle, Loader2 } from 'lucide-react';
import { toast } from 'sonner';

export default function Providers() {
  const queryClient = useQueryClient();
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [providerType, setProviderType] = useState<'api' | 'database'>('database');
  const [testingConnection, setTestingConnection] = useState<string | null>(null);

  // API Provider State
  const [apiProvider, setApiProvider] = useState({
    name: '',
    kind: 'device_reputation',
    base_url: '',
    auth_type: 'api_key',
    credentials: { api_key: '' },
    timeout_ms: 1500,
    retry_count: 1,
    rate_limit_rps: 10,
    enabled: true,
  });

  // Database Provider State
  const [dbProvider, setDbProvider] = useState({
    name: '',
    kind: 'customer_identity',
    base_url: 'postgresql://postgres:password@localhost:5432/dbname',
    auth_type: 'database',
    credentials: {
      query_template: '',
      feature_mapping: {},
    },
    timeout_ms: 3000,
    retry_count: 1,
    rate_limit_rps: 10,
    enabled: true,
  });

  const [queryTemplate, setQueryTemplate] = useState('');
  const [featureMappingJson, setFeatureMappingJson] = useState('{\n  "id_duplicate_count": "customer_count",\n  "has_duplicates": "customer_count > 1"\n}');

  const { data: providers, isLoading } = useQuery({
    queryKey: ['providers'],
    queryFn: getProviders,
  });

  const createMutation = useMutation({
    mutationFn: createProvider,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['providers'] });
      toast.success('Provider created successfully');
      setIsDialogOpen(false);
      resetForm();
    },
    onError: (error: any) => {
      toast.error(error.message || 'Failed to create provider');
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteProvider,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['providers'] });
      toast.success('Provider deleted');
    },
  });

  const toggleMutation = useMutation({
    mutationFn: toggleProvider,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['providers'] });
      toast.success('Provider status updated');
    },
  });

  const testConnectionMutation = useMutation({
    mutationFn: testDatabaseConnection,
    onSuccess: (data) => {
      if (data.success) {
        toast.success('Database connection successful!');
      } else {
        toast.error(`Connection failed: ${data.error || 'Unknown error'}`);
      }
      setTestingConnection(null);
    },
    onError: (error: any) => {
      toast.error(error.message || 'Connection test failed');
      setTestingConnection(null);
    },
  });

  const resetForm = () => {
    setApiProvider({
      name: '',
      kind: 'device_reputation',
      base_url: '',
      auth_type: 'api_key',
      credentials: { api_key: '' },
      timeout_ms: 1500,
      retry_count: 1,
      rate_limit_rps: 10,
      enabled: true,
    });
    setDbProvider({
      name: '',
      kind: 'customer_identity',
      base_url: 'postgresql://postgres:password@localhost:5432/dbname',
      auth_type: 'database',
      credentials: {
        query_template: '',
        feature_mapping: {},
      },
      timeout_ms: 3000,
      retry_count: 1,
      rate_limit_rps: 10,
      enabled: true,
    });
    setQueryTemplate('');
    setFeatureMappingJson('{\n  "id_duplicate_count": "customer_count",\n  "has_duplicates": "customer_count > 1"\n}');
  };

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();

    if (providerType === 'database') {
      // Parse feature mapping JSON
      try {
        const featureMapping = JSON.parse(featureMappingJson);
        const providerData = {
          ...dbProvider,
          credentials: {
            query_template: queryTemplate,
            feature_mapping: featureMapping,
          },
        };
        createMutation.mutate(providerData);
      } catch (err) {
        toast.error('Invalid JSON in feature mapping');
      }
    } else {
      createMutation.mutate(apiProvider);
    }
  };

  const handleTestConnection = (providerName: string) => {
    setTestingConnection(providerName);
    testConnectionMutation.mutate(providerName);
  };

  const isDatabaseProvider = (kind: string) => {
    return ['database', 'customer_identity', 'loan_portfolio', 'business_verification', 'payment_behavior', 'officer_behavior'].includes(kind);
  };

  // SQL Templates for quick start
  const sqlTemplates = {
    customer_identity: `-- Check for duplicate National IDs
SELECT 
    id_number,
    COUNT(DISTINCT id) as customer_count,
    ARRAY_AGG(DISTINCT cmcid) as customer_ids,
    ARRAY_AGG(DISTINCT full_name) as names
FROM customer
WHERE id_number = :national_id
  AND id_number IS NOT NULL
GROUP BY id_number`,
    
    loan_portfolio: `-- Get customer loan portfolio
SELECT 
    COUNT(*) as active_loan_count,
    COALESCE(SUM(disbursed_amount), 0) as total_disbursed,
    COALESCE(SUM(principal), 0) as total_outstanding
FROM customer_loan
WHERE customer_id = :customer_id 
  AND status = 'ACTIVE'`,
    
    business_verification: `-- Verify business TIN
SELECT 
    cb.tin_verified,
    cb.business_name,
    cb.owner_name,
    c.full_name as customer_name,
    CASE 
        WHEN cb.owner_name = c.full_name THEN true
        ELSE false
    END as owner_name_match
FROM customer_business cb
JOIN customer c ON cb.customer_id = c.id
WHERE cb.customer_id = :customer_id
ORDER BY cb.created_at DESC
LIMIT 1`,
  };

  if (isLoading) {
    return <div className="flex items-center justify-center h-96">Loading providers...</div>;
  }

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-4xl font-bold mb-2">Data Providers</h1>
          <p className="text-muted-foreground">Configure external APIs and database queries for fraud detection</p>
        </div>

        <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
          <DialogTrigger asChild>
            <Button className="bg-gradient-primary gap-2">
              <Plus className="h-4 w-4" />
              Add Provider
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Create New Provider</DialogTitle>
              <DialogDescription>
                Create a provider to fetch fraud detection features from external APIs or databases
              </DialogDescription>
            </DialogHeader>

            <Tabs value={providerType} onValueChange={(v) => setProviderType(v as any)} className="w-full">
              <TabsList className="grid w-full grid-cols-2">
                <TabsTrigger value="database" className="gap-2">
                  <Database className="h-4 w-4" />
                  Database Provider
                </TabsTrigger>
                <TabsTrigger value="api" className="gap-2">
                  <Globe className="h-4 w-4" />
                  API Provider
                </TabsTrigger>
              </TabsList>

              {/* Database Provider Tab */}
              <TabsContent value="database" className="space-y-4">
                <form onSubmit={handleCreate} className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="db-name">Provider Name *</Label>
                      <Input
                        id="db-name"
                        placeholder="CustomerIdentityProvider"
                        value={dbProvider.name}
                        onChange={(e) => setDbProvider({ ...dbProvider, name: e.target.value })}
                        required
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="db-kind">Provider Type *</Label>
                      <Select
                        value={dbProvider.kind}
                        onValueChange={(value) => {
                          setDbProvider({ ...dbProvider, kind: value });
                          // Set template query
                          if (sqlTemplates[value as keyof typeof sqlTemplates]) {
                            setQueryTemplate(sqlTemplates[value as keyof typeof sqlTemplates]);
                          }
                        }}
                      >
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="customer_identity">Customer Identity</SelectItem>
                          <SelectItem value="loan_portfolio">Loan Portfolio</SelectItem>
                          <SelectItem value="business_verification">Business Verification</SelectItem>
                          <SelectItem value="payment_behavior">Payment Behavior</SelectItem>
                          <SelectItem value="officer_behavior">Officer Behavior</SelectItem>
                          <SelectItem value="database">Custom Database Query</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="db-connection">Database Connection String *</Label>
                    <Input
                      id="db-connection"
                      placeholder="postgresql://user:password@host:port/database"
                      value={dbProvider.base_url}
                      onChange={(e) => setDbProvider({ ...dbProvider, base_url: e.target.value })}
                      required
                    />
                    <p className="text-xs text-muted-foreground">
                      Format: postgresql://username:password@hostname:port/database_name
                    </p>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="query-template">SQL Query Template *</Label>
                    <Textarea
                      id="query-template"
                      placeholder="SELECT COUNT(*) as customer_count FROM customer WHERE id_number = :national_id"
                      value={queryTemplate}
                      onChange={(e) => setQueryTemplate(e.target.value)}
                      className="font-mono text-sm min-h-[200px]"
                      required
                    />
                    <p className="text-xs text-muted-foreground">
                      Use <code className="bg-muted px-1 py-0.5 rounded">:parameter_name</code> for parameters (e.g., :national_id, :customer_id)
                    </p>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="feature-mapping">Feature Mapping (JSON) *</Label>
                    <Textarea
                      id="feature-mapping"
                      placeholder='{"id_duplicate_count": "customer_count"}'
                      value={featureMappingJson}
                      onChange={(e) => setFeatureMappingJson(e.target.value)}
                      className="font-mono text-sm min-h-[120px]"
                      required
                    />
                    <p className="text-xs text-muted-foreground">
                      Map database column names to feature names. Supports expressions like "customer_count &gt; 1"
                    </p>
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="db-timeout">Timeout (ms)</Label>
                      <Input
                        id="db-timeout"
                        type="number"
                        value={dbProvider.timeout_ms}
                        onChange={(e) => setDbProvider({ ...dbProvider, timeout_ms: parseInt(e.target.value) })}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="db-rate">Rate Limit (queries/sec)</Label>
                      <Input
                        id="db-rate"
                        type="number"
                        value={dbProvider.rate_limit_rps}
                        onChange={(e) => setDbProvider({ ...dbProvider, rate_limit_rps: parseInt(e.target.value) })}
                      />
                    </div>
                  </div>

                  <Button type="submit" className="w-full bg-gradient-primary" disabled={createMutation.isPending}>
                    {createMutation.isPending ? 'Creating...' : 'Create Database Provider'}
                  </Button>
                </form>
              </TabsContent>

              {/* API Provider Tab */}
              <TabsContent value="api" className="space-y-4">
                <form onSubmit={handleCreate} className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="name">Provider Name *</Label>
                      <Input
                        id="name"
                        placeholder="DeviceCheckAPI"
                        value={apiProvider.name}
                        onChange={(e) => setApiProvider({ ...apiProvider, name: e.target.value })}
                        required
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="kind">Kind *</Label>
                      <Select
                        value={apiProvider.kind}
                        onValueChange={(value) => setApiProvider({ ...apiProvider, kind: value })}
                      >
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="device_reputation">Device Reputation</SelectItem>
                          <SelectItem value="id_blacklist">ID Blacklist</SelectItem>
                          <SelectItem value="sim_kyc">SIM KYC</SelectItem>
                          <SelectItem value="credit_bureau">Credit Bureau</SelectItem>
                          <SelectItem value="business_registry">Business Registry</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="base_url">API Base URL *</Label>
                    <Input
                      id="base_url"
                      value={apiProvider.base_url}
                      onChange={(e) => setApiProvider({ ...apiProvider, base_url: e.target.value })}
                      placeholder="https://api.provider.com"
                      required
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="api_key">API Key *</Label>
                    <Input
                      id="api_key"
                      type="password"
                      value={apiProvider.credentials.api_key}
                      onChange={(e) =>
                        setApiProvider({
                          ...apiProvider,
                          credentials: { api_key: e.target.value },
                        })
                      }
                      required
                    />
                  </div>

                  <div className="grid grid-cols-3 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="timeout">Timeout (ms)</Label>
                      <Input
                        id="timeout"
                        type="number"
                        value={apiProvider.timeout_ms}
                        onChange={(e) =>
                          setApiProvider({ ...apiProvider, timeout_ms: parseInt(e.target.value) })
                        }
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="retry">Retry Count</Label>
                      <Input
                        id="retry"
                        type="number"
                        value={apiProvider.retry_count}
                        onChange={(e) =>
                          setApiProvider({ ...apiProvider, retry_count: parseInt(e.target.value) })
                        }
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="rate">Rate Limit (RPS)</Label>
                      <Input
                        id="rate"
                        type="number"
                        value={apiProvider.rate_limit_rps}
                        onChange={(e) =>
                          setApiProvider({ ...apiProvider, rate_limit_rps: parseInt(e.target.value) })
                        }
                      />
                    </div>
                  </div>

                  <Button type="submit" className="w-full bg-gradient-primary" disabled={createMutation.isPending}>
                    {createMutation.isPending ? 'Creating...' : 'Create API Provider'}
                  </Button>
                </form>
              </TabsContent>
            </Tabs>
          </DialogContent>
        </Dialog>
      </div>

      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {providers?.map((provider: any) => (
          <Card key={provider.provider_id} className="shadow-card">
            <CardHeader>
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="h-10 w-10 rounded-lg bg-gradient-primary flex items-center justify-center">
                    {isDatabaseProvider(provider.kind) ? (
                      <Database className="h-5 w-5 text-white" />
                    ) : (
                      <Globe className="h-5 w-5 text-white" />
                    )}
                  </div>
                  <div>
                    <CardTitle className="text-lg">{provider.name}</CardTitle>
                    <p className="text-sm text-muted-foreground">{provider.kind}</p>
                  </div>
                </div>
                <Badge variant={provider.enabled ? 'default' : 'secondary'}>
                  {provider.enabled ? 'Active' : 'Disabled'}
                </Badge>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-2 text-sm mb-4">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Type:</span>
                  <span className="font-medium">{isDatabaseProvider(provider.kind) ? 'Database' : 'API'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Timeout:</span>
                  <span className="font-medium">{provider.timeout_ms}ms</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Rate Limit:</span>
                  <span className="font-medium">{provider.rate_limit_rps} RPS</span>
                </div>
              </div>

              <div className="flex gap-2">
                {isDatabaseProvider(provider.kind) && (
                  <Button
                    variant="outline"
                    size="sm"
                    className="flex-1"
                    onClick={() => handleTestConnection(provider.name)}
                    disabled={testingConnection === provider.name}
                  >
                    {testingConnection === provider.name ? (
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    ) : (
                      <TestTube className="h-4 w-4 mr-2" />
                    )}
                    Test DB
                  </Button>
                )}
                <Button
                  variant="outline"
                  size="sm"
                  className="flex-1"
                  onClick={() => toggleMutation.mutate(provider.name)}
                >
                  <Power className="h-4 w-4 mr-2" />
                  Toggle
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => deleteMutation.mutate(provider.name)}
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {providers?.length === 0 && (
        <Card className="shadow-card">
          <CardContent className="flex flex-col items-center justify-center py-16">
            <Database className="h-16 w-16 text-muted-foreground mb-4" />
            <h3 className="text-xl font-semibold mb-2">No providers configured</h3>
            <p className="text-muted-foreground mb-4">
              Add your first provider to start enriching fraud detection data
            </p>
            <p className="text-sm text-muted-foreground max-w-md text-center">
              Database providers query your internal data sources, while API providers fetch data from external services.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
