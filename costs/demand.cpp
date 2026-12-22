// Extra final-output control. Build a small DAG before projecting any features.
// The five-wave controller has a fixed horizon. Full depth already has ordered.
#include "core.hpp"

template<int W>
void demand(const Params &p,const Sample &sample,const Weights<W> &bank,Answer<W>& out,
            int *count=nullptr){
    Net net(p,sample.lines);
    constexpr int Cap=5*N+1;
    struct Step {int i,s,parent;};
    Step code[Cap];
    int id[N]={},len=0;
    for(int wave=0;wave<5;wave++){
        for(int i=net.n-1;i>=0;i--){
            int a,b;bool ok;int z=net.row(i,out.s,a,b,ok);
            int source=b<0?a:b;
            int parent=source<0?0:id[source];
            if(!id[i]||code[id[i]].parent!=parent||out.s[i]!=z){
                code[++len]={i,z,parent};
                id[i]=len;
                out.s[i]=z;
            }
        }
    }
    bool needed[Cap]={};
    for(int i=0;i<net.n;i++)needed[id[i]]=true;
    for(int r=len;r>=1;r--)if(needed[r])needed[code[r].parent]=true;
    V<W> v[Cap];v[0].fill(0.f);
    for(int r=1;r<=len;r++)if(needed[r]){
        auto [i,s,parent]=code[r];
        V<W> a;
        for(int k=0;k<W;k++)a[k]=v[parent][k]+bank.embed[i][s][k];
        bank.template multiply<1>(&a,v+r,i);
        if(count)++*count;
    }
    for(int i=0;i<net.n;i++)out.v[i]=v[id[i]];
}
template<int W>
void compare(const Params& p,const Panel& u,const string& model,int seed,int reps,bool audit){
    Weights<W> weights(false);
    vector<int> modes={Reuse,Smart,Poll,Suf,-1};
    mt19937 rng(seed);U expected=0;
    if(audit){
        auto truth=make_unique<Answer<W>[]>(5);
        for(auto s:u.items){
            Answer<W> out{};
            int cost=0;
            demand(p,*s,weights,out,&cost);
            reference(p,*s,5,true,weights,truth.get());
            require(out.same(truth[4],u.n),"DAG output");
            cout<<model<<','<<u.n<<",5,"<<s->k<<','<<s->id<<','<<W<<",demand,"<<cost<<','<<out.digest(u.n)<<'\n';
        }
        return;
    }
    for(int r=-1;r<reps;r++){
        shuffle(modes.begin(),modes.end(),rng);int rank=0;
        for(int mode:modes){
            U checksum=0;
            auto startCpu=clock();
            auto start=Clock::now();
            for(int j=0;j<2;j++)for(auto s:u.items){
                Answer<W> out;
                Bill dummy;
                if(mode<0)demand(p,*s,weights,out);
                else recurrent<W,1,false>(p,*s,5,mode,weights,out,dummy);
                checksum+=out.digest(u.n);
            }
            auto ns=chrono::duration_cast<chrono::nanoseconds>(Clock::now()-start).count();
            auto cpu=clock()-startCpu;
            if(!expected)expected=checksum;
            require(expected==checksum,"DAG clock mismatch");
            cout<<model<<','<<u.n<<",5,"<<W<<",dag,"<<r<<','<<rank++<<','<<(mode<0?"demand":labels[mode])
                <<",192,"<<ns<<','<<cpu<<','<<CLOCKS_PER_SEC<<','<<checksum<<'\n';
        }
    }
}
int main(int argc,char** argv){
    ios::sync_with_stdio(false);
    require(argc==5,"audit|bench seed reps test|all");
    bool audit=string(argv[1])=="audit";
    bool all=string(argv[4])=="all";
    require((!all||audit)&&(audit||string(argv[1])=="bench"),"mode");
    mt19937 random(stoi(argv[2]));
    vector<Sample> data;Sample u;ifstream input("input/test.txt");
    while(input>>u.n>>u.k>>u.id){
        require(u.n>=5&&u.n<=96,"length");
        u.lines.resize(u.n);for(auto& s:u.lines)if(!(input>>s))throw runtime_error("truncated");
        if(u.id<32||all)data.push_back(u);
    }
    vector<Task> tasks;
    for(string model:{"flat17","flat31","flat43","last17","last31","last43","line17","line31","line43"})
        for(int n:{24,48,96})for(int w:{16,32,64})tasks.push_back({model,n,5,w,1});
    shuffle(tasks.begin(),tasks.end(),random);
    if(audit)cout<<"model,n,T,k,id,width,method,affine,checksum\n";
    else cout<<"model,n,T,width,variant,rep,rank,method,requests,ns,cpu_tick,ticks_sec,checksum\n";
    for(auto t:tasks){
        Panel batch{t.n,5,{}};
        for(auto &s:data)if(s.n==t.n)batch.items.push_back(&s);
        require(batch.items.size()==(all?576:96),"panel");
        Params p("models/"+t.model+".txt");
        int seed=int(random()&0x7fffffff);
        #define DO(W) case W:compare<W>(p,batch,t.model,seed,stoi(argv[3]),audit);break
        switch(t.w){DO(16);DO(32);DO(64);}
        #undef DO
    }
    cerr<<"OK demand "<<argv[1]<<" "<<argv[2]<<"\n";
}
