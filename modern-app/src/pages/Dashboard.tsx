import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

const Dashboard = () => {
  const navigate = useNavigate()

  useEffect(() => {
    const token = localStorage.getItem('token')
    if (!token) {
      navigate('/login')
    }
  }, [navigate])

  const handleLogout = () => {
    localStorage.removeItem('token')
    navigate('/login')
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50 p-8">
      <div className="max-w-4xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">
            Hello World! 👋
          </h1>
          <Button
            onClick={handleLogout}
            variant="outline"
            className="border-2"
          >
            Logout
          </Button>
        </div>
        
        <Card className="shadow-2xl border-0">
          <CardHeader>
            <CardTitle className="text-2xl">Welcome to Your Dashboard</CardTitle>
            <CardDescription>
              This is a modern full-stack application built with React, FastAPI, Tailwind CSS, and shadcn/ui
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="p-6 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg border border-blue-100">
              <h3 className="text-lg font-semibold mb-2 text-blue-900">🚀 Features</h3>
              <ul className="list-disc list-inside space-y-1 text-blue-800">
                <li>Modern React frontend with TypeScript</li>
                <li>FastAPI backend with authentication</li>
                <li>Beautiful UI with Tailwind CSS and shadcn components</li>
                <li>Fully dockerized and production-ready</li>
              </ul>
            </div>
            
            <div className="p-6 bg-gradient-to-r from-indigo-50 to-purple-50 rounded-lg border border-indigo-100">
              <h3 className="text-lg font-semibold mb-2 text-indigo-900">✨ Tech Stack</h3>
              <div className="grid grid-cols-2 gap-2 text-indigo-800">
                <div>• React + TypeScript</div>
                <div>• FastAPI</div>
                <div>• Tailwind CSS</div>
                <div>• shadcn/ui</div>
                <div>• Docker</div>
                <div>• MCP Integration</div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

export default Dashboard

