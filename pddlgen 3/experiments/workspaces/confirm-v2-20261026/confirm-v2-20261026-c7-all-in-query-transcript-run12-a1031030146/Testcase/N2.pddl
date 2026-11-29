(define (problem n2)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 - table
    a b s - block
  )
  (:init
    (handempty c1)
    (ontable a t1)
    (ontable b t1)
    (ontable s t1)
    (clear a)
    (clear b)
    (clear s)
    (sealed s)
  )
  (:goal (and
    (on a b)
  ))
)
