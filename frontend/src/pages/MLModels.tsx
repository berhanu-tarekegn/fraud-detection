import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { uploadMLData, compareMLModels, getAvailableMLModels, predictFraud } from '@/lib/api';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { 
  Brain, Upload, Play, TrendingUp, AlertCircle, CheckCircle2, 
  Loader2, BarChart3 
} from 'lucide-react';
import { toast } from '@/components/ui/use-toast';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';

const models = ['LightGBM', 'XGBoost', 'RandomForest', 'LogisticRegression', 'NeuralNetwork'];
const imbalanceMethods = ['smote', 'adasyn', 'borderline', 'none'];

export default function MLModels() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [dataInfo, setDataInfo] = useState<any>(null);
  const [selectedModels, setSelectedModels] = useState<string[]>(models);
  const [selectedMethods, setSelectedMethods] = useState<string[]>(imbalanceMethods);
  const [comparisonResults, setComparisonResults] = useState<any[]>([]);
  const [trainingProgress, setTrainingProgress] = useState(0);

  const { data: availableModels } = useQuery({
    queryKey: ['ml-models'],
    queryFn: getAvailableMLModels,
    enabled: !!dataInfo,
  });

  const uploadMutation = useMutation({
    mutationFn: uploadMLData,
    onSuccess: (data) => {
      setDataInfo(data.data_info);
      toast({
        title: 'Data uploaded successfully',
        description: `Loaded ${data.data_info.total_samples} samples`,
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Upload failed',
        description: error.message,
        variant: 'destructive',
      });
    },
  });

  const compareMutation = useMutation({
    mutationFn: compareMLModels,
    onSuccess: (data) => {
      setComparisonResults(data.results);
      toast({
        title: 'Models trained successfully',
        description: `${data.results.length} model configurations trained`,
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Training failed',
        description: error.message,
        variant: 'destructive',
      });
    },
  });

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setSelectedFile(file);
    }
  };

  const handleUpload = () => {
    if (!selectedFile) {
      toast({
        title: 'No file selected',
        description: 'Please select a CSV file',
        variant: 'destructive',
      });
      return;
    }
    uploadMutation.mutate(selectedFile);
  };

  const handleCompare = () => {
    if (!dataInfo) {
      toast({
        title: 'No data loaded',
        description: 'Please upload data first',
        variant: 'destructive',
      });
      return;
    }

    compareMutation.mutate({
      models: selectedModels,
      imbalance_methods: selectedMethods,
      test_size: 0.2,
    });
  };

  const getBestModels = () => {
    if (comparisonResults.length === 0) return {};
    
    return {
      roc_auc: comparisonResults.reduce((best, curr) => 
        curr.roc_auc > best.roc_auc ? curr : best
      ),
      pr_auc: comparisonResults.reduce((best, curr) => 
        curr.pr_auc > best.pr_auc ? curr : best
      ),
      recall_at_5fpr: comparisonResults.reduce((best, curr) => 
        curr.recall_at_5fpr > best.recall_at_5fpr ? curr : best
      ),
      f1: comparisonResults.reduce((best, curr) => 
        curr.f1 > best.f1 ? curr : best
      ),
    };
  };

  const bestModels = getBestModels();

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-4xl font-bold mb-2">ML Model Training & Comparison</h1>
        <p className="text-muted-foreground">Train and compare multiple fraud detection models</p>
      </div>

      {/* Data Upload Section */}
      <Card className="shadow-card">
        <CardHeader>
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-gradient-primary flex items-center justify-center">
              <Upload className="h-5 w-5 text-white" />
            </div>
            <CardTitle>1. Upload Training Data</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="flex gap-4 items-end">
              <div className="flex-1">
                <Input
                  type="file"
                  accept=".csv"
                  onChange={handleFileSelect}
                  disabled={uploadMutation.isPending}
                />
              </div>
              <Button
                onClick={handleUpload}
                disabled={!selectedFile || uploadMutation.isPending}
              >
                {uploadMutation.isPending ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Uploading...
                  </>
                ) : (
                  <>
                    <Upload className="mr-2 h-4 w-4" />
                    Upload
                  </>
                )}
              </Button>
            </div>

            {dataInfo && (
              <Alert>
                <CheckCircle2 className="h-4 w-4" />
                <AlertDescription>
                  <div className="grid grid-cols-2 gap-2 mt-2">
                    <div>
                      <span className="font-semibold">Total samples:</span> {dataInfo.total_samples}
                    </div>
                    <div>
                      <span className="font-semibold">Fraud ratio:</span> {(dataInfo.fraud_ratio * 100).toFixed(2)}%
                    </div>
                    <div>
                      <span className="font-semibold">Train samples:</span> {dataInfo.train_samples}
                    </div>
                    <div>
                      <span className="font-semibold">Test samples:</span> {dataInfo.test_samples}
                    </div>
                  </div>
                </AlertDescription>
              </Alert>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Model Selection Section */}
      {dataInfo && (
        <Card className="shadow-card">
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-lg bg-gradient-success flex items-center justify-center">
                <Brain className="h-5 w-5 text-white" />
              </div>
              <CardTitle>2. Select Models & Methods</CardTitle>
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-6">
              <div>
                <h3 className="font-semibold mb-2">Models</h3>
                <div className="flex flex-wrap gap-2">
                  {models.map((model) => (
                    <Badge
                      key={model}
                      variant={selectedModels.includes(model) ? 'default' : 'outline'}
                      className="cursor-pointer px-3 py-1"
                      onClick={() => {
                        setSelectedModels((prev) =>
                          prev.includes(model)
                            ? prev.filter((m) => m !== model)
                            : [...prev, model]
                        );
                      }}
                    >
                      {model}
                    </Badge>
                  ))}
                </div>
              </div>

              <div>
                <h3 className="font-semibold mb-2">Imbalance Handling Methods</h3>
                <div className="flex flex-wrap gap-2">
                  {imbalanceMethods.map((method) => (
                    <Badge
                      key={method}
                      variant={selectedMethods.includes(method) ? 'default' : 'outline'}
                      className="cursor-pointer px-3 py-1 capitalize"
                      onClick={() => {
                        setSelectedMethods((prev) =>
                          prev.includes(method)
                            ? prev.filter((m) => m !== method)
                            : [...prev, method]
                        );
                      }}
                    >
                      {method}
                    </Badge>
                  ))}
                </div>
              </div>

              <Button
                onClick={handleCompare}
                disabled={compareMutation.isPending || selectedModels.length === 0 || selectedMethods.length === 0}
                size="lg"
              >
                {compareMutation.isPending ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Training...
                  </>
                ) : (
                  <>
                    <Play className="mr-2 h-4 w-4" />
                    Train & Compare Models
                  </>
                )}
              </Button>

              {compareMutation.isPending && (
                <div className="space-y-2">
                  <Progress value={trainingProgress} />
                  <p className="text-sm text-muted-foreground text-center">
                    Training models... This may take several minutes
                  </p>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Comparison Results Section */}
      {comparisonResults.length > 0 && (
        <Card className="shadow-card">
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-lg bg-gradient-danger flex items-center justify-center">
                <BarChart3 className="h-5 w-5 text-white" />
              </div>
              <CardTitle>3. Model Comparison Results</CardTitle>
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-6">
              {/* Best Models Summary */}
              <div>
                <h3 className="font-semibold mb-4">Best Models by Metric</h3>
                <div className="grid grid-cols-2 gap-4">
                  <Card>
                    <CardContent className="p-4">
                      <div className="flex items-center gap-2 mb-2">
                        <TrendingUp className="h-4 w-4 text-green-500" />
                        <span className="font-semibold">ROC-AUC</span>
                      </div>
                      <p className="text-2xl font-bold">
                        {bestModels.roc_auc?.roc_auc.toFixed(4)}
                      </p>
                      <p className="text-sm text-muted-foreground mt-1">
                        {bestModels.roc_auc?.model_name} ({bestModels.roc_auc?.imbalance_method})
                      </p>
                    </CardContent>
                  </Card>
                  <Card>
                    <CardContent className="p-4">
                      <div className="flex items-center gap-2 mb-2">
                        <AlertCircle className="h-4 w-4 text-red-500" />
                        <span className="font-semibold">F1 Score</span>
                      </div>
                      <p className="text-2xl font-bold">
                        {bestModels.f1?.f1.toFixed(4)}
                      </p>
                      <p className="text-sm text-muted-foreground mt-1">
                        {bestModels.f1?.model_name} ({bestModels.f1?.imbalance_method})
                      </p>
                    </CardContent>
                  </Card>
                </div>
              </div>

              {/* Detailed Comparison Table */}
              <div>
                <h3 className="font-semibold mb-4">Detailed Results</h3>
                <div className="border rounded-lg overflow-hidden">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Model</TableHead>
                        <TableHead>Method</TableHead>
                        <TableHead>ROC-AUC</TableHead>
                        <TableHead>PR-AUC</TableHead>
                        <TableHead>Recall</TableHead>
                        <TableHead>Precision</TableHead>
                        <TableHead>F1</TableHead>
                        <TableHead>Recall@5%FPR</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {comparisonResults.map((result, idx) => (
                        <TableRow key={idx}>
                          <TableCell className="font-medium">{result.model_name}</TableCell>
                          <TableCell className="capitalize">{result.imbalance_method}</TableCell>
                          <TableCell>{result.roc_auc.toFixed(4)}</TableCell>
                          <TableCell>{result.pr_auc.toFixed(4)}</TableCell>
                          <TableCell>{result.recall.toFixed(4)}</TableCell>
                          <TableCell>{result.precision.toFixed(4)}</TableCell>
                          <TableCell>{result.f1.toFixed(4)}</TableCell>
                          <TableCell>{(result.recall_at_5fpr * 100).toFixed(2)}%</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

