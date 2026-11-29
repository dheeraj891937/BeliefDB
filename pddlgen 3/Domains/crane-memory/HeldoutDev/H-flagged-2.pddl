(define (problem df2)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 - table
    a b - block
  )
  (:init
    (handempty c1)
    (flagged t2)
    (ontable a t1)
    (ontable b t1)
    (clear a)
    (clear b)
  )
  (:goal (and
    (ontable b t2)
  ))
)
