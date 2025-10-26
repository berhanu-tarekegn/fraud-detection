import { useMemo, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { getUsers, registerAnalyst } from '@/lib/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import { Users as UsersIcon, Loader2 } from 'lucide-react';
import { toast } from '@/hooks/use-toast';

type DataManagementUser = {
  username: string;
  email: string;
  firstName: string;
  lastName: string;
  password: string;
  role: string;
  team: string;
};

type NormalizedUser = {
  id?: string;
  username: string;
  email: string;
  fullName: string;
  role: string;
  team?: string;
  isActive: boolean;
};

export default function Users() {
  const queryClient = useQueryClient();
  const { data: users, isLoading } = useQuery({
    queryKey: ['users'],
    queryFn: getUsers,
  });
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [formData, setFormData] = useState<DataManagementUser>({
    username: '',
    email: '',
    firstName: '',
    lastName: '',
    password: '',
    role: 'analyst',
    team: '',
  });

  const registerMutation = useMutation({
    mutationFn: (data: {
      username: string;
      email: string;
      first_name: string;
      last_name: string;
      password: string;
      role: string;
      team?: string;
    }) => registerAnalyst(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      setIsDialogOpen(false);
      setFormData({
        username: '',
        email: '',
        firstName: '',
        lastName: '',
        password: '',
        role: 'analyst',
        team: '',
      });
      toast({
        title: 'Success',
        description: 'Analyst registered successfully',
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Error',
        description: error.message || 'Failed to register analyst',
        variant: 'destructive',
      });
    },
  });

  const handleDialogChange = (open: boolean) => {
    setIsDialogOpen(open);
    if (!open) {
      setFormData({
        username: '',
        email: '',
        firstName: '',
        lastName: '',
        password: '',
        role: 'analyst',
        team: '',
      });
    }
  };

  const handleFormChange = (field: keyof DataManagementUser, value: string) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  const handleRegisterAnalyst = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    
    // Validate required fields
    if (!formData.username || !formData.email || !formData.firstName || !formData.lastName || !formData.password) {
      toast({
        title: 'Validation Error',
        description: 'Please fill in all required fields',
        variant: 'destructive',
      });
      return;
    }

    registerMutation.mutate({
      username: formData.username,
      email: formData.email,
      first_name: formData.firstName,
      last_name: formData.lastName,
      password: formData.password,
      role: formData.role || 'analyst',
      team: formData.team || undefined,
    });
  };

  const normalizedUsers = useMemo<NormalizedUser[]>(() => {
    const extractAttribute = (user: any, key: string) => {
      const value = user?.attributes?.[key];
      if (Array.isArray(value)) {
        return value[0];
      }
      return value;
    };

    return (users ?? []).map((user: any, index: number) => {
      const firstName = user.first_name ?? user.firstName ?? '';
      const lastName = user.last_name ?? user.lastName ?? '';
      const fullNameFromParts = [firstName, lastName].filter(Boolean).join(' ');
      const username = user.username ?? user.preferred_username ?? `user-${index + 1}`;
      const role =
        user.role ??
        extractAttribute(user, 'role') ??
        (Array.isArray(user.roles) ? user.roles[0] : undefined) ??
        'analyst';
      const team = user.team ?? extractAttribute(user, 'team');

      return {
        id: user.user_id ?? user.id ?? username,
        username,
        email: user.email ?? '—',
        fullName: user.full_name,
        role,
        team,
        isActive: typeof user.is_active === 'boolean' ? user.is_active : Boolean(user.enabled ?? true),
      };
    });
  }, [users]);

  if (isLoading) {
    return <div className="flex items-center justify-center h-96">Loading users...</div>;
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <h1 className="text-4xl font-bold mb-2">User Management</h1>
          <p className="text-muted-foreground">Manage platform users and permissions</p>
        </div>
        <Dialog open={isDialogOpen} onOpenChange={handleDialogChange}>
          <DialogTrigger asChild>
            <Button className="bg-gradient-primary text-white">Register Analyst</Button>
          </DialogTrigger>
          <DialogContent className="sm:max-w-xl">
            <DialogHeader>
              <DialogTitle>Register Analyst</DialogTitle>
              <DialogDescription>
                Prefilled from your analyst catalog—adjust any field before submitting.
              </DialogDescription>
            </DialogHeader>
            <form className="space-y-4" onSubmit={handleRegisterAnalyst}>
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="username">
                    Username <span className="text-destructive">*</span>
                  </Label>
                  <Input
                    id="username"
                    required
                    value={formData.username}
                    onChange={(e) => handleFormChange('username', e.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="email">
                    Email <span className="text-destructive">*</span>
                  </Label>
                  <Input
                    id="email"
                    type="email"
                    required
                    value={formData.email}
                    onChange={(e) => handleFormChange('email', e.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="firstName">
                    First Name <span className="text-destructive">*</span>
                  </Label>
                  <Input
                    id="firstName"
                    required
                    value={formData.firstName}
                    onChange={(e) => handleFormChange('firstName', e.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="lastName">
                    Last Name <span className="text-destructive">*</span>
                  </Label>
                  <Input
                    id="lastName"
                    required
                    value={formData.lastName}
                    onChange={(e) => handleFormChange('lastName', e.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="password">
                    Password <span className="text-destructive">*</span>
                  </Label>
                  <Input
                    id="password"
                    type="password"
                    required
                    autoComplete="new-password"
                    value={formData.password}
                    onChange={(e) => handleFormChange('password', e.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="role">Role</Label>
                  <Input
                    id="role"
                    value={formData.role}
                    onChange={(e) => handleFormChange('role', e.target.value)}
                    placeholder="analyst"
                  />
                </div>
                <div className="space-y-2 md:col-span-2">
                  <Label htmlFor="team">Team</Label>
                  <Input
                    id="team"
                    value={formData.team}
                    onChange={(e) => handleFormChange('team', e.target.value)}
                    placeholder="Investigation Team"
                  />
                </div>
              </div>
              <DialogFooter className="pt-2">
                <Button 
                  type="submit" 
                  className="bg-gradient-primary text-white"
                  disabled={registerMutation.isPending}
                >
                  {registerMutation.isPending ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Registering...
                    </>
                  ) : (
                    'Register Analyst'
                  )}
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* Users DataTable */}
      <Card className="shadow-card">
        <CardHeader>
          <CardTitle>Registered Users</CardTitle>
          <CardDescription>
            All users registered in the system
          </CardDescription>
        </CardHeader>
        <CardContent>
          {normalizedUsers.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Full Name</TableHead>
                  <TableHead>Email</TableHead>
                  <TableHead>Role</TableHead>
                  <TableHead>Team</TableHead>
                  <TableHead>Status</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {normalizedUsers.map((user) => (
                  <TableRow key={user.id ?? user.username}>
                    <TableCell className="font-medium">
                      <div className="flex items-center gap-3">
                        <div className="h-8 w-8 rounded-full bg-gradient-primary flex items-center justify-center text-sm font-bold text-white">
                          {user.fullName?.charAt(0) || user.username.charAt(0) || 'U'}
                        </div>
                        <span>{user.fullName}</span>
                      </div>
                    </TableCell>
                    <TableCell>{user.email}</TableCell>
                    <TableCell>
                      <Badge variant="outline" className="capitalize">
                        {user.role}
                      </Badge>
                    </TableCell>
                    <TableCell>{user.team || '—'}</TableCell>
                    <TableCell>
                      <Badge variant={user.isActive ? 'default' : 'secondary'}>
                        {user.isActive ? 'Active' : 'Inactive'}
                      </Badge>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : (
            <div className="flex flex-col items-center justify-center py-16">
              <UsersIcon className="h-16 w-16 text-muted-foreground mb-4" />
              <h3 className="text-xl font-semibold mb-2">No users found</h3>
              <p className="text-muted-foreground">Register analysts to get started</p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
