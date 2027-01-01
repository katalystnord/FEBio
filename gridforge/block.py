"""block.py N FILE: a block of N x N x N hex8 cells pulled 10 %, free to thin. Neo-Hookean, E 1, v 0.3.
By hand: with FEBio's neo-Hookean, sx = (mu (l^2-1) + lam ln J)/J and sy = 0."""
import sys
n=int(sys.argv[1]); m=n+1; I=lambda i,j,k:1+i+m*(j+m*k); o=open(sys.argv[2],'w'); w=o.write
w('<?xml version="1.0"?>\n<febio_spec version="4.0"><Module type="solid"/><Control><analysis>STATIC</analysis><time_steps>1</time_steps><step_size>1</step_size><solver type="solid"><symmetric_stiffness>symmetric</symmetric_stiffness></solver></Control><Material><material id="1" name="m" type="neo-Hookean"><density>1</density><E>1</E><v>0.3</v></material></Material><Mesh><Nodes name="all">')
for k in range(m):
    for j in range(m):
        for i in range(m): w(f'<node id="{I(i,j,k)}">{i/n},{j/n},{k/n}</node>\n')
w('</Nodes><Elements type="hex8" name="P">'); e=0
for k in range(n):
    for j in range(n):
        for i in range(n): e+=1; w(f'<elem id="{e}">'+','.join(str(I(*p)) for p in((i,j,k),(i+1,j,k),(i+1,j+1,k),(i,j+1,k),(i,j,k+1),(i+1,j,k+1),(i+1,j+1,k+1),(i,j+1,k+1)))+'</elem>\n')
w('</Elements>'); R=range(m)
for name,ids in(('x0',[I(0,j,k) for j in R for k in R]),('x1',[I(n,j,k) for j in R for k in R]),('y0',[I(i,0,k) for i in R for k in R]),('z0',[I(i,j,0) for i in R for j in R])): w(f'<NodeSet name="{name}">{",".join(map(str,ids))}</NodeSet>')
w('</Mesh><MeshDomains><SolidDomain name="P" mat="m"/></MeshDomains><Boundary>')
for s in 'xyz': w(f'<bc name="{s}0" node_set="{s}0" type="zero displacement">'+''.join(f'<{d}_dof>{int(d==s)}</{d}_dof>' for d in 'xyz')+'</bc>')
w(f'<bc name="pull" node_set="x1" type="prescribed displacement"><dof>x</dof><value lc="1">0.1</value><relative>0</relative></bc></Boundary><LoadData><load_controller id="1" name="lc" type="loadcurve"><interpolate>LINEAR</interpolate><extend>CONSTANT</extend><points><pt>0,0</pt><pt>1,1</pt></points></load_controller></LoadData><Output><plotfile type="febio"><var type="displacement"/></plotfile><logfile><element_data data="sx;sy">1,{e}</element_data><node_data data="uy;uz">{I(n,n,n)}</node_data></logfile></Output></febio_spec>\n')
