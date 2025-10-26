import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { getUsers } from '@/lib/api';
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
import { Trash2, Users as UsersIcon } from 'lucide-react';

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

const dataManagementUsers: DataManagementUser[] = [
  {
    username: 'jane.analyst',
    email: 'jane.analyst@fraud.com',
    firstName: 'Jane',
    lastName: 'Analyst',
    password: 'SecurePass123!',
    role: 'analyst',
    team: 'Fraud Investigation',
  },
  {
    username: 'mike.ops',
    email: 'mike.ops@risklabs.io',
    firstName: 'Michael',
    lastName: 'Thompson',
    password: 'OpsGuardian!@#',
    role: 'ops_manager',
    team: 'Operations Control',
  },
  {
    username: 'sara.lead',
    email: 'sara.lead@watchguard.ai',
    firstName: 'Sara',
    lastName: 'Leadbetter',
    password: 'LeadSafe#2023',
    role: 'team_lead',
    team: 'High-Risk Review',
  },
  {
    username: 'li.data',
    email: 'li.data@insights.ai',
    firstName: 'Li',
    lastName: 'Zhang',
    password: 'DataPulse987$',
    role: 'data_scientist',
    team: 'Behavioral Analytics',
  },
  {
    username: 'omari.supervisor',
    email: 'omari.supervisor@trustshield.io',
    firstName: 'Omari',
    lastName: 'Njoroge',
    password: 'TrustAnchor42!',
    role: 'supervisor',
    team: 'Case Management',
  },
];

export default function Users() {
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
    role: '',
    team: '',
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
        role: '',
        team: '',
      });
    }
  };

  const handleFormChange = (field: keyof DataManagementUser, value: string) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  const handleRegisterAnalyst = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    // TODO: send `formData` to the registration endpoint when it becomes available.
    console.log('Analyst registration payload ready for submission:', formData);
    setIsDialogOpen(false);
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
                  <Label htmlFor="username">Username</Label>
                  <Input
                    id="username"
                    value={formData.username}
                    onChange={(e) => handleFormChange('username', e.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="email">Email</Label>
                  <Input
                    id="email"
                    type="email"
                    value={formData.email}
                    onChange={(e) => handleFormChange('email', e.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="firstName">First Name</Label>
                  <Input
                    id="firstName"
                    value={formData.firstName}
                    onChange={(e) => handleFormChange('firstName', e.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="lastName">Last Name</Label>
                  <Input
                    id="lastName"
                    value={formData.lastName}
                    onChange={(e) => handleFormChange('lastName', e.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="password">Password</Label>
                  <Input
                    id="password"
                    type="password"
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
                  />
                </div>
                <div className="space-y-2 md:col-span-2">
                  <Label htmlFor="team">Team</Label>
                  <Input
                    id="team"
                    value={formData.team}
                    onChange={(e) => handleFormChange('team', e.target.value)}
                  />
                </div>
              </div>
              <DialogFooter className="pt-2">
                <Button type="submit" className="bg-gradient-primary text-white">
                  Save &amp; Continue
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {normalizedUsers.map((user) => (
          <Card key={user.id ?? user.username} className="shadow-card">
            <CardHeader>
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="h-12 w-12 rounded-full bg-gradient-primary flex items-center justify-center text-lg font-bold">
                    {user.fullName?.charAt(0) || user.username.charAt(0) || 'U'}
                  </div>
                  <div>
                    <CardTitle className="text-lg">{user.fullName}</CardTitle>
                    <p className="text-sm text-muted-foreground">@{user.username}</p>
                  </div>
                </div>
                <Badge variant={user.isActive ? 'default' : 'secondary'}>
                  {user.isActive ? 'Active' : 'Inactive'}
                </Badge>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Email:</span>
                  <span className="font-medium truncate ml-2">{user.email}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Role:</span>
                  <Badge variant="outline" className="capitalize">
                    {user.role}
                  </Badge>
                </div>
                {user.team && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Team:</span>
                    <span className="font-medium">{user.team}</span>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card className="shadow-card">

        <CardContent className="pt-4">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Username</TableHead>
                <TableHead>Email</TableHead>
                <TableHead>First Name</TableHead>
                <TableHead>Last Name</TableHead>
                <TableHead>Password</TableHead>
                <TableHead>Role</TableHead>
                <TableHead>Team</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {dataManagementUsers.map((user) => (
                <TableRow key={user.username}>
                  <TableCell className="font-medium">{user.username}</TableCell>
                  <TableCell className="truncate">{user.email}</TableCell>
                  <TableCell>{user.firstName}</TableCell>
                  <TableCell>{user.lastName}</TableCell>
                  <TableCell className="font-mono text-xs">{user.password}</TableCell>
                  <TableCell>
                    <Badge variant="outline" className="capitalize">
                      {user.role.split('_').join(' ')}
                    </Badge>
                  </TableCell>
                  <TableCell>{user.team}</TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end">
                      <Button
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8 text-destructive"
                        aria-label={`Delete ${user.username}`}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {normalizedUsers.length === 0 && (
        <Card className="shadow-card">
          <CardContent className="flex flex-col items-center justify-center py-16">
            <UsersIcon className="h-16 w-16 text-muted-foreground mb-4" />
            <h3 className="text-xl font-semibold mb-2">No users found</h3>
            <p className="text-muted-foreground">Register users to get started</p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
